#include <ts.h>

#define handler() &handler_
void handler_(connection *conn)
{
    char buffer[128];
    memset(buffer, 0, 128);
    conn->send("Welcome to server\n", 19);
    conn->recv(buffer, 127);
    printf("Received: %s\n", buffer);
    return;
}

int main()
{
    server *serv;

    serv = tcpserver(8585, handler());
    if (serv && !serv->ok())
    {
        printf("Error: %s\n", serv->err());
        return -1;
    }

    printf("Listening to port %d\n", 8585);
    return serv->listen();
}
