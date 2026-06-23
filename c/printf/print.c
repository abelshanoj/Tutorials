#include<unistd.h>
#include<stdlib.h>
#include "print.h"
#include<string.h>

char* my_chardup(const char c){
    static char buffer[2];
    char* p=buffer;
    *p++=c;
    *p='\0';
    return buffer;
}

int get_number_length(int n){
    int size=0;
    if(n<0){
        size++;
        n*=-1;
    }
    while(n){
        size++;
        n/=10;
    }
    return size;
}

char *my_itoa(int n){
    int len=get_number_length(n);
    char *buffer=malloc(len+1);
    if (!buffer) return NULL;
    char *p=buffer+len;
    int sign=n>0;
    if(n<0) n=-n;
    *p='\0';
    do{
        *--p=n%10+'0';
        n/=10;
    }while(n);
    if(sign==0) *--p='-';

    // shift string to start of buffer if needed
    if (p != buffer) {
        memmove(buffer, p, strlen(p) + 1);
    }

    return buffer;
}

extern size_t my_strlen(const char* str){
    unsigned int n;
    const char* p;
    for(p=str,n=0;*p;p++,n++);
    return n;
}

int my_puts(const char *str){
    if (my_strlen(str)<1){
        return -1;
    }
    return write(1,str,my_strlen(str));
}

int print(const char *fmt,...){
    unsigned char *ap;
    const char *f;
    State s;

    my_va_start(ap);
    f=fmt;
    s=wait4char;

    do{
        if (s & wait4char){
            switch(*f){
                case '%':
                    s=wait4fmt;
                    break;
                default:
                    my_putchar(*f);
            }
        }
        else if(s & wait4fmt){
            switch(*f){
                case '%':
                    my_putchar(*f);
                    s=wait4char;
                    break;
                
                case 's':
                    my_puts(my_va_arg(ap,char *));
                    s=wait4char;
                    break;  
                
                case 'c':
                    my_putchar(*ap);
                    ap+=4;
                    s=wait4char;
                    break;

                case 'd':
                    char *tmp=my_itoa(my_va_arg(ap,int));
                    my_puts(tmp);
                    free(tmp);
                    s=wait4char;
                    break;

                default:
                    s=wait4char;
                    ap+=1;
                    break;
            }
        }
    }while(*f++);
    return 0;

}
