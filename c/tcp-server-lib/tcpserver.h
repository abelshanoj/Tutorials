#define _GNU_SOURCE
#include <stdio.h>
#include <unistd.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <stdbool.h>
#include <assert.h>
#include <errno.h>
#include <unistd.h>

typedef unsigned char int8;
typedef unsigned short int int16;
typedef unsigned int int32;
typedef unsigned long long int int64;

#define $c (char *)
#define $i (int)
#define $1 (int8 *)
#define $2 (int16)
#define $4 (int32)
#define $8 (int64)
#define public __attribute__((visibility("default")))
#define private __attribute__((visibility("hidden"))) static
#define init __attribute((constructor))

#define reterr(x)                                                      \
    do                                                                 \
    {                                                                  \
        server *_srv;                                                  \
        int16 _sz, _len;                                               \
                                                                       \
        _sz = sizeof(struct s_server) + (_len = $2 strlen($c(x))) + 1; \
        _srv = (server *)malloc($i _sz);                               \
        assert(_srv);                                                  \
        memset($c _srv, 0, $i _sz);                                    \
        _srv->status = Errstatus;                                      \
        _srv->err = &errfunction;                                      \
        _srv->ok = &okfunction;                                        \
        memcpy($c _srv->errmsg, $c(x), $i _len);                       \
        globalsrv = _srv;                                              \
                                                                       \
        return _srv;                                                   \
    } while (0)

enum
{
    Errstatus,
    Okstatus
};

struct s_connection
{
    int32 fd;
    int8 host[16];
    int16 port;
    int (*recv)(char *, int);
    int (*send)(char *, int);
};

typedef struct s_connection connection;

typedef void (*callback)(connection *);
struct s_server
{
    int32 fd;
    int8 status : 1;
    bool (*ok)(void);
    char *(*err)(void);
    callback cb;
    int (*listen)(void);
    int8 errmsg[];
};
typedef struct s_server server;

// int main(void);
// private
// void handler_(connection *);
private
init void start(void);
private
bool okfunction(void);
private
char *errfunction(void);
public
server *tcpserver(int16, callback);
private
int listenfunction(void);
private
int sendfunction(char *, int);
private
int recvfunction(char *, int);