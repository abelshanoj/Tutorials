#ifndef PRINT_H
#define PRINT_H

#include<unistd.h>

#define my_putchar(x) (write(1,my_chardup(x),1));

typedef unsigned char *my_va_list;

#define my_va_start(ap) \
    ( (ap) = (unsigned char *)__builtin_frame_address(0) + 12 )

#define my_va_arg(ap, type) \
    ( *(type *)((ap += sizeof(type)) - sizeof(type)) )

#define my_va_end(ap) (ap = (my_va_list)0)

#define wait4char   1
#define wait4fmt    2
typedef unsigned char State;

char* my_chardup(const char c);
int get_number_length(int n);
char *my_itoa(int n);
extern size_t my_strlen(const char* str);
int my_puts(const char *str);
int print(const char *fmt,...);


#endif
