#include <tcpserver.h>

public server *globalsrv;
public connection *globalconn;

// #define handler() &handler_
// private void handler_(connection *conn)
// {
//     char buffer[128];
//     memset(buffer, 0, 128);
//     conn->send("Welcome to server\n", 19);
//     conn->recv(buffer, 127);
//     printf("Received: %s\n", buffer);
//     return;
// }

private init void start()
{
    globalsrv = (server *)0;
    globalconn = (connection *)0;
    return;
}

private bool okfunction()
{
    if (!globalsrv)
    {
        return false;
    }

    return (globalsrv->status == Okstatus) ? true : false;
}

private char *errfunction()
{
    if (!globalsrv)
    {
        return "Global srv is not initialized";
    }
    else if (globalsrv->status != Errstatus)
    {
        return "no error";
    }
    else
    {
        return $c globalsrv->errmsg;
    }
}

public server *tcpserver(int16 port, callback cb)
{
    signed int ret;
    int32 s;
    struct sockaddr_in sock;
    server *srv;
    int16 size;

    if (globalsrv)
        reterr($1 "TCP server already initialized");

    ret = socket(AF_INET, SOCK_STREAM, 0);
    if (ret < 0)
    {
        reterr($1 "Failed to initialize socket");
    }
    else
    {
        s = $4 ret;
    }

    sock.sin_family = AF_INET;
    sock.sin_port = htons($i port);
    sock.sin_addr.s_addr = INADDR_ANY;

    ret = bind($i s, (struct sockaddr *)&sock, sizeof(sock));
    if (ret)
    {
        close($i s);
        reterr($1 "Unable to bind to the port");
    }

    ret = listen($i s, 10);
    if (ret)
    {
        close($i s);
        reterr($1 "Unable to listen to the port");
    }

    size = sizeof(struct s_server);
    srv = (struct s_server *)malloc($i size);
    assert(srv);
    memset($c srv, 0, $i size);

    srv->fd = s;
    srv->status = Okstatus;
    srv->err = &errfunction;
    srv->ok = &okfunction;
    srv->cb = cb;
    srv->listen = &listenfunction;
    globalsrv = srv;

    return srv;
}

private int listenfunction()
{
    int32 s;
    signed int ret;
    struct sockaddr_in sock;
    socklen_t len;
    socklen_t *lenptr;
    connection *conn;
    int16 size;

    if (!globalsrv)
        return -1;
    else if (globalsrv->status == Errstatus)
        return -1;

    if (fork())
        exit(0);

    size = sizeof(struct s_connection);
    len = sizeof(struct sockaddr_in);
    lenptr = &len;

    while (true)
    {
        ret = accept(globalsrv->fd, (struct sockaddr *)&sock, lenptr);
        if (ret < 0)
        {
            sleep(2);
            continue;
        }
        else
            s = $4 ret;

        conn = (connection *)malloc($i size);
        if (!conn)
        {
            close($i s);
            sleep(2);
            continue;
        }

        memset($c conn, 0, $i size);
        conn->fd = s;
        inet_ntop(AF_INET, &sock, (char *)conn->host, sizeof(conn->host));
        conn->port = $2 htons(sock.sin_port);
        conn->send = &sendfunction;
        conn->recv = &recvfunction;

        if (fork())
        {
            close($i s);
            if (conn)
                free(conn);
            continue;
        }

        globalconn = conn;
        globalsrv->cb(conn);
        exit(0);
    }

    exit(0);
    return 0;
}

private int recvfunction(char *c, int size)
{
    if (!globalconn || !c || !size)
        return -1;
    else
        return read($i globalconn->fd, c, size);
}

private int sendfunction(char *c, int size)
{
    if (!globalconn || !c || !size)
        return -1;
    else
        return write($i globalconn->fd, c, size);
}

// int main()
// {
//     server *serv;

//     serv = tcpserver(8585, handler());
//     if (serv && !serv->ok())
//     {
//         printf("Error: %s\n", serv->err());
//         return -1;
//     }

//     printf("Listening to port %d\n", 8585);
//     return serv->listen();
// }