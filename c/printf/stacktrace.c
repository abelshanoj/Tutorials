#include<stdio.h>
#define add(x,y) (x+y)
#define return_add(x) (&x)
void inspect(int count,...){
    printf("In inspect():\n");
    printf("&count = %p\n", &count);
    int x=5;
    printf("&x     = %p\n", &x);
}
int main(){
    // inspect(3,4,5,6);
    // int y=8;
    // printf("%d\n",y);
    // printf("&y     = %p\n", &y);

    // int x=3;
    // int y=((x+=4)-4);

    int q=56;
    printf("%d\n",sizeof(q));

    return 0;
}

