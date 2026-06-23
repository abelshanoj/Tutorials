#include<stdio.h>
#include <sys/socket.h>
#include<stdlib.h>
#include <sys/un.h>
#include <unistd.h>
#include<string.h>
#include <netinet/in.h>
#include <netinet/ip.h>
#include<arpa/inet.h>
#include <sys/select.h>

#define LISTENINGADDR "0.0.0.0"
#define MAX_CLIENTS 10

int client_sockets[MAX_CLIENTS];
char *error;

int s_init(int port){
    int sfd=socket(AF_INET,SOCK_STREAM,0);

    if(sfd==-1){

        error="Unable to initialize the socket";

        return -1;

    }

    struct sockaddr_in s_addr;

    s_addr.sin_family=AF_INET;

    s_addr.sin_port=htons(port);

    s_addr.sin_addr.s_addr=inet_addr(LISTENINGADDR);

    memset(&s_addr,0,sizeof(s_addr));

    if((bind(sfd,(struct sockaddr *)&s_addr,sizeof(s_addr)))==-1){

        close(sfd);

        error="Unable to bind the socket";

        return -1;

    }

    if((listen(sfd,10))==-1){

        close(sfd);

        error="Unable to listen to specified port";

        return -1;

    }
    return sfd;
}



int client_accept(int sfd){
    int cfd;
    struct sockaddr_in c_addr;

    socklen_t addrlen=0;

    memset(&c_addr,0,sizeof(c_addr));

    cfd=accept(sfd,(struct sockaddr *)&c_addr,&addrlen);

    if(cfd==-1){
        error="Client accept failed";
        return -1;
    }

    return cfd;

}

int c_select(int sfd){
    int max_fd=sfd;
    int retval;
    fd_set rfds;
    struct timeval tv;

    FD_ZERO(&rfds);
    FD_SET(sfd, &rfds);

    tv.tv_sec = 5;
    tv.tv_usec = 0;

    retval = select(max_fd+1, &rfds, NULL, NULL, &tv);

    if (retval == -1)
        perror("select()");
    else if (retval)
        printf("Data is available now.\n");
        /* FD_ISSET(0, &rfds) will be true. */
    else
        printf("No data within five seconds.\n");
}


int main(int argc, char *argv[]){
    char *port;
    int sfd,cfd;
    
    for (int i=0;i<MAX_CLIENTS;i++){
        client_sockets[i]=0;
    }

    if (argc < 2){
        fprintf(stderr,"Usage: %s <listening port>\n",argv[0]);
        return -1;
    }
    else{
        port=argv[1];
        sfd=s_init(atoi(port));

        if(sfd==-1){
            fprintf(stderr,"%s/n",error);
            return -1;
        }

        printf("Listening on %s:%s\n",LISTENINGADDR,port);

        while(1){
            int activity=c_select(sfd);

        }
    }
    return 0;
}
