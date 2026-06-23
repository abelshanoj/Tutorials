#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <errno.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <sys/socket.h>
#include <netinet/ip.h>
#include <assert.h>

#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <cassert>

const size_t k_max_msg = 4096;
const size_t BUFFER_SIZE = 64 * 1024; // 64KB

struct ReadBuffer
{
    char data[BUFFER_SIZE];
    size_t read_pos = 0;  // where we consume from
    size_t write_pos = 0; // where new data gets written into

    size_t readable() const { return write_pos - read_pos; }
    size_t writable() const { return BUFFER_SIZE - write_pos; }
    char *read_ptr() { return data + read_pos; }
    char *write_ptr() { return data + write_pos; }

    // Shift unconsumed data back to the front to make room
    void compact()
    {
        if (read_pos == 0)
            return;
        memmove(data, data + read_pos, readable());
        write_pos -= read_pos;
        read_pos = 0;
    }

    // Try to fill buffer from socket — one syscall
    int fill(int fd)
    {
        if (writable() == 0)
            compact();
        ssize_t rv = read(fd, write_ptr(), writable());
        if (rv <= 0)
            return -1; // EOF or error
        write_pos += (size_t)rv;
        return 0;
    }

    // Consume n bytes from the buffer (caller ensures they exist)
    void consume(size_t n)
    {
        assert(n <= readable());
        read_pos += n;
    }
};

struct WriteBuffer
{
    char data[BUFFER_SIZE];
    size_t read_pos = 0;
    size_t write_pos = 0;

    size_t readable() const { return write_pos - read_pos; }

    void push(const char *src, size_t n)
    {
        assert(write_pos + n <= BUFFER_SIZE); // add growth logic for production
        memcpy(data + write_pos, src, n);
        write_pos += n;
    }

    void push_message(const char *msg, uint32_t len)
    {
        push(reinterpret_cast<char *>(&len), 4); // header
        push(msg, len);                          // body
    }

    // Flush as much as possible — may not send all in one call
    int flush(int fd)
    {
        while (readable() > 0)
        {
            ssize_t rv = write(fd, data + read_pos, readable());
            if (rv <= 0)
                return -1;
            read_pos += (size_t)rv;
        }
        read_pos = write_pos = 0; // reset when fully flushed
        return 0;
    }
};

// Try to parse one complete message from the buffer.
// Returns:  1 = got a message (len + body filled)
//           0 = not enough data yet, need more from socket
//          -1 = error
int try_parse_message(ReadBuffer &rbuf, uint32_t &out_len, char *out_body)
{
    // Need at least the 4-byte header
    if (rbuf.readable() < 4)
        return 0;

    uint32_t len = 0;
    memcpy(&len, rbuf.read_ptr(), 4); // peek at header

    if (len > k_max_msg)
        return -1; // reject oversized

    // Need header + full body
    if (rbuf.readable() < 4 + len)
        return 0;

    // We have a complete message — consume it
    rbuf.consume(4);
    memcpy(out_body, rbuf.read_ptr(), len);
    rbuf.consume(len);

    out_len = len;
    return 1;
}

static void msg(const char *msg)
{
    fprintf(stderr, "%s\n", msg);
}

static void die(const char *msg)
{
    int err = errno;
    fprintf(stderr, "[%d] %s\n", err, msg);
    abort();
}

static int32_t read_full(int fd, char *buf, size_t n)
{
    while (n > 0)
    {
        ssize_t rv = read(fd, buf, n);
        if (rv <= 0)
        {
            return -1; // error, or unexpected EOF
        }
        assert((size_t)rv <= n);
        n -= (size_t)rv;
        buf += rv;
    }
    return 0;
}

static int32_t write_all(int fd, const char *buf, size_t n)
{
    while (n > 0)
    {
        ssize_t rv = write(fd, buf, n);
        if (rv <= 0)
        {
            return -1; // error
        }
        assert((size_t)rv <= n);
        n -= (size_t)rv;
        buf += rv;
    }
    return 0;
}

static int32_t one_request(int connfd)
{
    // 4 bytes header
    char rbuf[4 + k_max_msg];
    errno = 0;
    int32_t err = read_full(connfd, rbuf, 4);
    if (err)
    {
        msg(errno == 0 ? "EOF" : "read() error");
        return err;
    }

    uint32_t len = 0;
    memcpy(&len, rbuf, 4); // assume little endian
    if (len > k_max_msg)
    {
        msg("too long");
        return -1;
    }

    // request body
    err = read_full(connfd, &rbuf[4], len);
    if (err)
    {
        msg("read() error");
        return err;
    }

    // do something
    fprintf(stderr, "client says: %.*s\n", len, &rbuf[4]);

    // reply using the same protocol
    const char reply[] = "world";
    char wbuf[4 + sizeof(reply)];
    len = (uint32_t)strlen(reply);
    memcpy(wbuf, &len, 4);
    memcpy(&wbuf[4], reply, len);
    return write_all(connfd, wbuf, 4 + len);
}

int32_t handle_connection(int connfd)
{
    ReadBuffer rbuf; // fresh buffers per connection
    WriteBuffer wbuf;
    char body[k_max_msg];

    while (true)
    { // keep handling messages until connection closes
        // Parse loop — fill until we have a complete message
        uint32_t len = 0;
        while (true)
        {
            int res = try_parse_message(rbuf, len, body);
            if (res < 0)
                return -1; // protocol error
            if (res > 0)
                break; // got a complete message

            if (rbuf.fill(connfd) < 0)
            {
                msg("client disconnected or read error");
                return 0; // normal EOF — not an error
            }
        }

        // Process and queue response
        fprintf(stderr, "client says: %.*s\n", len, body);
        wbuf.push_message("world", (uint32_t)strlen("world"));

        // Flush response immediately
        if (wbuf.flush(connfd) < 0)
            return -1;
    }
}

int main()
{
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0)
    {
        die("socket()");
    }

    int val = 1;
    setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &val, sizeof(val));

    struct sockaddr_in addr = {};
    addr.sin_family = AF_INET;
    addr.sin_port = ntohs(1239);
    addr.sin_addr.s_addr = ntohl(0);

    if (bind(fd, (const struct sockaddr *)&addr, sizeof(addr)))
    {
        die("bind()");
    }
    if (listen(fd, SOMAXCONN))
    {
        die("listen()");
    }

    while (true)
    {
        struct sockaddr_in client_addr = {};
        socklen_t addrlen = sizeof(client_addr);

        int connfd = accept(fd, (struct sockaddr *)&client_addr, &addrlen);
        if (connfd < 0)
        {
            continue;
        } // accept error, try again

        handle_connection(connfd); // blocks until this client is done
        close(connfd);
    }
    return 0;
}