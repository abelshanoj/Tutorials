#include<stdio.h>
#include<stdlib.h>

extern size_t my_strlen(const char* str){
    unsigned int n;
    const char* p;
    for(p=str,n=0;*p;p++,n++);
    return n;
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

char *reverse_str(char *str){
    int i=-1,j=my_strlen(str);
    while (j>++i)
    {
        char temp=str[i];
        str[i]=str[--j];
        str[j]=temp;
    }
    return (str);
}

char *my_itoa(int n){
    int len=get_number_length(n);
    int sign=1;
    int i=-1;
    char *str;
    if(n<0){
        sign=-1;
        n*=-1;
    }
    if (!(str=malloc(sizeof(char *)*(len+1)))){
        return NULL;
    }
    while(n){
        str[++i]=(n%10)+'0';
        n/=10; 
    }
    if(sign==-1){
        str[++i]='-';
    }
    str[++i]='\0';
    return reverse_str(str);
}



int main(){
    // abel -> leba
    // abc -> cba
    char ans[]="abc";
    char *res=reverse_str(ans);
    printf("%s\n",ans);

    int n=-123;
    char *num=my_itoa(n);
    printf("%s\n",num);
    return 0;
}