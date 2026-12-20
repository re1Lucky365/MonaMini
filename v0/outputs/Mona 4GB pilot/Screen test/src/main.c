// MONA / private bench build for Waveshare RP2350-Touch-LCD-4 only.
// No networking or writes to the onboard card. Touch events go to USB.
#include <stdio.h>
#include <string.h>
#include "pico/stdlib.h"
#include "pico/stdio_usb.h"
#include "hardware/i2c.h"
#include "bsp_st7701.h"
#include "pio_rgb.h"
#define W 480
#define H 480
#define T 0x5d
static uint16_t pixels[H][W] __attribute__((aligned(4)));
static pio_rgb_info_t rgb;
static bsp_display_info_t lcd;
static bsp_display_interface_t *screen;
static bool read_touch(uint16_t addr,uint8_t *p,int len) {
    uint8_t r[]={(uint8_t)(addr>>8),(uint8_t)addr};
    return i2c_write_timeout_us(i2c1,T,r,2,true,2000)==2 &&
           i2c_read_timeout_us(i2c1,T,p,len,false,2000)==len;
}
static bool begin_touch(void){
    i2c_init(i2c1,400000);
    for(int i=6;i<=7;i++){gpio_set_function(i,GPIO_FUNC_I2C);gpio_pull_up(i);}
    gpio_init(16);gpio_set_dir(16,GPIO_OUT);gpio_put(16,0);
    gpio_init(17);gpio_set_dir(17,GPIO_OUT);gpio_put(17,0);
    sleep_ms(50);gpio_put(16,1);sleep_ms(60);gpio_set_dir(17,GPIO_IN);sleep_ms(220);
    uint8_t id[4];
    return read_touch(0x8140,id,4) && !memcmp(id,"911",3);
}
static void dot(int x,int y,uint16_t col){
    for(int i=-6;i<=6;i++) for(int j=-6;j<=6;j++)
        if(i*i+j*j<=36 && (unsigned)(y+i)<H && (unsigned)(x+j)<W)
            pixels[y+i][x+j]=col;
}
static void touch(void){
    uint8_t st=0,d[8],reset[]={0x81,0x4e,0};
    if(!read_touch(0x814e,&st,1) || !(st&128))return;
    if((st&15)>0 && (st&15)<=5 && read_touch(0x814f,d,8)){
        int x=d[1]+256*d[2], y=d[3]+256*d[4];
        if(x<W && y<H){dot(x,y,0xff00); if(stdio_usb_connected())printf("TOUCH %d %d\n",x,y);}
    }
    i2c_write_timeout_us(i2c1,T,reset,3,false,2000);
}
static void bars(void){
    const uint16_t colors[]={0xf800,0x07e0,0x001f};
    for(int y=0;y<H;y++)for(int x=0;x<W;x++)
        pixels[y][x]=(x<4 || y<4 || x>=476 || y>=476)?0xffff:colors[x/160];
}
static bool good;
// ASCII commands plus one little-endian RGB565 row. FNV-1a protects each row.
static void command(char *s){
    if(!strcmp(s,"ID")){printf("MONA4 480 480 %d\n",good);return;}
    if(!strcmp(s,"BARS")){bars();puts("OK");return;}
    if(strncmp(s,"ROW ",4)){puts("ERR");return;}
    unsigned y=0,hash=0;
    char *p=s+4;
    while(*p>='0' && *p<='9' && p<s+7)y=10*y+(*p++-'0');
    if(p==s+4 || y>=H || *p!=' ' || strlen(p+1)!=8){puts("ERR");return;}
    while(*++p){
        char c=*p;
        if(c>='0'&&c<='9')hash=16*hash+c-'0';
        else if(c>='a'&&c<='f')hash=16*hash+c-'a'+10;
        else {puts("ERR");return;}
    }
    static uint8_t row[W*2];
    uint32_t sum=2166136261u;
    absolute_time_t end=make_timeout_time_ms(650);
    for(int i=0;i<W*2;){
        int c=getchar_timeout_us(800);
        if(time_reached(end)){puts("TIMEOUT");return;}
        if(c>=0){row[i++]=(uint8_t)c;sum=(sum^(uint8_t)c)*16777619u;}
    }
    if(sum!=hash){puts("CRC");return;}
    memcpy(pixels[y],row,sizeof row);printf("ROW %u\n",y);
}
int main(void){
    stdio_init_all();sleep_ms(150);
    rgb.width=W;rgb.height=H;rgb.transfer_size=W*80;rgb.pclk_freq=BSP_LCD_PCLK_FREQ;
    rgb.framebuffer1=&pixels[0][0];
    lcd.width=W;lcd.height=H;lcd.brightness=70;lcd.user_data=&rgb;
    bsp_display_new_st7701(&screen,&lcd);screen->init();
    bars();good=begin_touch();
    char s[48];size_t n=0;bool overflow=false;
    absolute_time_t next=get_absolute_time();
    while(1){
        int c=getchar_timeout_us(500);
        if(c=='\n'){s[n]=0;if(n && !overflow)command(s);n=0;overflow=false;}
        else if(c>=0 && c!='\r'){if(n<sizeof s-1)s[n++]=(char)c;else overflow=true;}
        if(good && time_reached(next)){touch();next=make_timeout_time_ms(24);}
    }
}
