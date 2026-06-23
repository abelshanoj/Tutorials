#ifndef MY_ARGS_H

#define MY_ARGS_H

typedef unsigned char *my_va_list;

#define my_va_start(ap) \
    ( (ap) = (unsigned char *)__builtin_frame_address(0) + 12 )

#define my_va_arg(ap, type) \
    ( *(type *)((ap += sizeof(type)) - sizeof(type)) )

#define my_va_end(ap) (ap = (my_va_list)0)

#endif