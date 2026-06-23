#include <stdio.h>

// llibrary side: typedef
typedef void (*price_cb)(int current_price, void *context);

// library side: contract

void check_price_alert(int current_price, price_cb callback, void *context)
{
    callback(current_price, context);
}

// user side: data-store

typedef struct
{
    int target_price;
    const char *username;
} UserSettings;

// user side: reaction logic

void price_alert_handler(int current_price, void *context)
{
    UserSettings *settings = (UserSettings *)context;
    if (current_price >= settings->target_price)
    {
        printf("ALERT for %s: Price hit %d! (Target was %d)\n",
               settings->username, current_price, settings->target_price);
    }
    else
    {
        printf("Keep waiting, %s... Current price is only %d.\n",
               settings->username, current_price);
    }
}

int main()
{
    UserSettings my_settings = {.target_price = 70, .username = "Abel"};
    check_price_alert(100, price_alert_handler, &my_settings);
    check_price_alert(50, price_alert_handler, &my_settings);
    return 0;
}