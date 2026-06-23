#include<stdio.h>
#include "my_args.h"

int sum(int n,...){
    int total=0;
    my_va_list ap;
    my_va_start(ap);
    for (int i = 0; i < n; i++)
    {
        total+=my_va_arg(ap,int);
    }
    my_va_end(ap);
    return total;
}
int main(){
    int m=sum(4,1,2,3,4);
    printf("%d\n",m);
}