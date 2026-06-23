#include<stdio.h>
#include<stdlib.h>

int main(){
    int n;
    printf("%s","Enter a number");
    scanf("%d",&n);
    
    int* arr=(int*) malloc(n,sizeof(int));
    
    if arr==NULL{ printf("%s","Malloc Failed"); }
    for(int i=0;i<10;i++){
        arr[i]=i;
        printf("%d",arr[i]);
    }

    free(arr);
}
