/*
 * SPDX-FileCopyrightText: 2026 The LineageOS Project
 * SPDX-License-Identifier: Apache-2.0
 *
 * Lets apps pair the Echo's Zigbee radio. The router firmware in the radio
 * takes text commands on /dev/ttyMT2, which only root can open. This passes
 * three of them on, and nothing else, from the socket init makes for it,
 * /dev/socket/lidar_zigbee:
 *
 *   status   the radio's state
 *   pair     forget any network and look for an open one for 4 minutes
 *   leave    leave the network and stay off
 *
 * Every line the radio sends goes to every client. "status net=no-reply" is
 * this service's own, for a radio that does not answer, such as one with
 * another firmware.
 *
 * With arguments, TTY and SOCKET PATH, it makes its own socket, for tests.
 */
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>

#define MAX_CLIENTS 8
#define LINE_BYTES 160
#define REPLY_MS 2000

struct line {
    char text[LINE_BYTES];
    size_t length;
    bool too_long;
};

struct client {
    int fd;
    struct line line;
};

static struct client clients[MAX_CLIENTS];
static int radio;
static long long asked_at; /* 0 with no answer due */

static long long now_ms(void) {
    struct timespec ts;

    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1000LL + ts.tv_nsec / 1000000;
}

static int open_radio(const char* path) {
    struct termios t;
    int fd = open(path, O_RDWR | O_NOCTTY | O_NONBLOCK | O_CLOEXEC);

    if (fd < 0) return -1;
    if (tcgetattr(fd, &t) != 0) {
        close(fd);
        return -1;
    }
    /* Everything off: cfmakeraw() alone leaves flow control and more on. */
    t.c_iflag = 0;
    t.c_oflag = 0;
    t.c_lflag = 0;
    t.c_cflag = CS8 | CREAD | CLOCAL;
    t.c_cc[VMIN] = 0;
    t.c_cc[VTIME] = 0;
    cfsetispeed(&t, B115200);
    cfsetospeed(&t, B115200);
    if (tcsetattr(fd, TCSANOW, &t) != 0) {
        close(fd);
        return -1;
    }
    tcflush(fd, TCIOFLUSH);
    return fd;
}

static void drop(struct client* c) {
    close(c->fd);
    c->fd = -1;
}

static void send_line(struct client* c, const char* text) {
    char out[LINE_BYTES + 2];
    int n = snprintf(out, sizeof(out), "%s\n", text);

    /* A client that does not read is dropped, so it cannot hold up others. */
    if (send(c->fd, out, n, MSG_DONTWAIT | MSG_NOSIGNAL) != n) drop(c);
}

static void send_all(const char* text) {
    for (int i = 0; i < MAX_CLIENTS; i++) {
        if (clients[i].fd >= 0) send_line(&clients[i], text);
    }
}

static void ask_radio(const char* command) {
    char out[16];
    /* The first line end closes anything half received. */
    int n = snprintf(out, sizeof(out), "\n%s\n", command);

    if (write(radio, out, n) == n && asked_at == 0) asked_at = now_ms();
}

static void on_client_line(struct client* c, const char* text) {
    if (strcmp(text, "status") == 0 || strcmp(text, "pair") == 0 || strcmp(text, "leave") == 0) {
        ask_radio(text);
    } else {
        send_line(c, "error unknown");
    }
}

static void on_radio_line(const char* text) {
    /* The bootloader's menu and a restart's noise are not answers. */
    if (strncmp(text, "status ", 7) != 0 && strncmp(text, "error ", 6) != 0 &&
        strcmp(text, "ok") != 0) {
        return;
    }
    asked_at = 0;
    send_all(text);
}

/* Adds a byte. True when it ends a line that is not empty. */
static bool add_byte(struct line* l, char byte) {
    if (byte == '\n' || byte == '\r') {
        bool complete = l->length > 0 && !l->too_long;

        l->text[l->length] = '\0';
        l->length = 0;
        l->too_long = false;
        return complete;
    }
    if (l->length < sizeof(l->text) - 1) {
        l->text[l->length++] = byte;
    } else {
        l->too_long = true;
    }
    return false;
}

static int listen_socket(const char* path) {
    struct sockaddr_un address = {.sun_family = AF_UNIX};
    const char* fd = getenv("ANDROID_SOCKET_lidar_zigbee");
    int s;

    if (!path) return fd ? atoi(fd) : -1;
    s = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
    snprintf(address.sun_path, sizeof(address.sun_path), "%s", path);
    unlink(path);
    if (s < 0 || bind(s, (struct sockaddr*)&address, sizeof(address)) != 0) return -1;
    return s;
}

int main(int argc, char** argv) {
    int listener = listen_socket(argc > 2 ? argv[2] : NULL);
    struct line radio_line = {.length = 0};

    signal(SIGPIPE, SIG_IGN);
    radio = open_radio(argc > 1 ? argv[1] : "/dev/ttyMT2");
    if (radio < 0 || listener < 0 || listen(listener, 4) != 0) {
        fprintf(stderr, "lidar-zigbeed: %s: %s\n", radio < 0 ? "radio" : "socket", strerror(errno));
        return 1;
    }
    for (int i = 0; i < MAX_CLIENTS; i++) clients[i].fd = -1;

    for (;;) {
        struct pollfd p[MAX_CLIENTS + 2] = {{.fd = radio, .events = POLLIN},
                                            {.fd = listener, .events = POLLIN}};
        char data[256];
        int timeout = -1;
        ssize_t n;

        for (int i = 0; i < MAX_CLIENTS; i++) {
            p[i + 2].fd = clients[i].fd;
            p[i + 2].events = POLLIN;
        }
        if (asked_at) {
            long long left = asked_at + REPLY_MS - now_ms();
            timeout = left > 0 ? (int)left : 0;
        }
        if (poll(p, MAX_CLIENTS + 2, timeout) < 0 && errno != EINTR) return 1;
        if (asked_at && now_ms() - asked_at >= REPLY_MS && !(p[0].revents & POLLIN)) {
            asked_at = 0;
            send_all("status net=no-reply");
        }

        if (p[0].revents & POLLIN) {
            n = read(radio, data, sizeof(data));
            for (ssize_t i = 0; i < n; i++) {
                if (add_byte(&radio_line, data[i])) on_radio_line(radio_line.text);
            }
        } else if (p[0].revents) {
            return 1; /* init starts it again */
        }
        for (int i = 0; i < MAX_CLIENTS; i++) {
            struct client* c = &clients[i];

            if (c->fd < 0 || c->fd != p[i + 2].fd || !p[i + 2].revents) continue;
            n = read(c->fd, data, sizeof(data));
            if (n <= 0) {
                drop(c);
                continue;
            }
            for (ssize_t j = 0; j < n && c->fd >= 0; j++) {
                if (add_byte(&c->line, data[j])) on_client_line(c, c->line.text);
            }
        }
        if (p[1].revents & POLLIN) {
            int fd = accept4(listener, NULL, NULL, SOCK_CLOEXEC);
            int i = 0;

            while (i < MAX_CLIENTS && clients[i].fd >= 0) i++;
            if (fd >= 0 && i == MAX_CLIENTS) {
                close(fd);
            } else if (fd >= 0) {
                memset(&clients[i], 0, sizeof(clients[i]));
                clients[i].fd = fd;
                ask_radio("status");
            }
        }
    }
}
