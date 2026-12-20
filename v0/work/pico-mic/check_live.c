#include <unistd.h>
// Host-side diagnostic. Opens only Mona Stereo, never the default device.
// Prints levels and hardware dial changes. No audio files or playback.
#include <CoreAudio/CoreAudio.h>
#include <portaudio.h>
#include <pa_mac_core.h>
#include <libusb.h>
#include <math.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static int match(AudioDeviceID id) {
    UInt32 val=0, n=sizeof(val);
    AudioObjectPropertyAddress attr={kAudioDevicePropertyTransportType,kAudioObjectPropertyScopeGlobal,kAudioObjectPropertyElementMain};
    return AudioObjectGetPropertyData(id,&attr,0,NULL,&n,&val)==0 && val==kAudioDeviceTransportTypeUSB;
}
static int knob(libusb_device_handle *dev,double at) {
    static uint32_t prev=UINT32_MAX;
    uint32_t s[7]={0};
    int cnt=libusb_control_transfer(dev,0xc0,0x53,0,0,(unsigned char*)s,sizeof s,300);
    if(cnt!=sizeof s) {printf("USB status %d\n",cnt);return 1;}
    if(prev!=s[6]) printf("Dial %.2fs events=%u level=%ddB mute=%d\n",at,s[6],(int32_t)s[4],s[5]);
    prev=s[6];
    return 0;
}
static double db(double v){return v>0?20*log10(v):-160.;}
int main(int argc,char**argv) {
    setbuf(stdout,NULL);
    unsigned seconds=argc>1?atoi(argv[1]):4;
    if(!seconds||seconds>120)return 1;
    libusb_context *ctx=NULL;
    if(libusb_init(&ctx)!=0) return 1;
    libusb_device_handle *dev=libusb_open_device_with_vid_pid(ctx,0xcafe,0x4004);
    if(!dev||knob(dev,0))return 2;
    int dialonly=argc>2&&strcmp(argv[2],"dial")==0;
    PaStream *stream=NULL;
    PaError e;
    if(!dialonly){
        e=Pa_Initialize(); if(e)goto err;
        int idx=-1;
        for(int i=0;i<Pa_GetDeviceCount();i++){
            const PaDeviceInfo *d=Pa_GetDeviceInfo(i);
            if(d && d->maxInputChannels==1 && d->maxOutputChannels==2 && !strcmp(d->name,"Mona Stereo")) {
                if(idx>=0) return 3;
                idx=i;
            }
        }
        if(idx<0){puts("Mona Stereo unavailable");return 3;}
        PaStreamParameters in={idx,1,paFloat32,0.100,NULL};
        e=Pa_OpenStream(&stream,&in,NULL,48000,480,paDitherOff,NULL,NULL);if(e)goto err;
        if(!match(PaMacCore_GetStreamInputDevice(stream)))return 4;
        e=Pa_StartStream(stream);if(e)goto err;
        puts("Mona Stereo USB input, mono 48 kHz, levels only");
    }
    unsigned chunks=0,over=0,valid=0,clip=0;
    const int miconly=argc>2 && strcmp(argv[2],"mic")==0;
    for(unsigned q=0;q<seconds*2;q++){
        if(getenv("MONA_STOP_FILE") && access(getenv("MONA_STOP_FILE"), F_OK)==0){seconds=q/2;break;}
        double sum=0,pk=0,bar=0;
        int live=0;
        for(int b=0;b<50;b++){
            if(!miconly && b%5==0 && knob(dev,q*0.5+b*0.01))return 5;
            if(dialonly){usleep(10000);continue;}
            float buf[480];
            e=Pa_ReadStream(stream,buf,480);
            if(e==paInputOverflowed)over++; else if(e)goto err;
            double sq=0;
            for(int i=0;i<480;i++){
                double v=fabs(buf[i]);
                if(v>pk)pk=v;
                if(v>=.99996)clip++;
                sq+=v*v;
            }
            if(sq>0)live++;
            sum+=sq;
            if(sq>bar)bar=sq;
        }
        valid+=live; chunks+=50;
        if(!dialonly)printf("Mic %4.1f rms %.1f loudest10ms %.1f peak %.1f active %d/50\n",.5*(q+1),db(sqrt(sum/24000)),db(sqrt(bar/480)),db(pk),live);
    }
    if(stream){
        Pa_StopStream(stream);Pa_CloseStream(stream); Pa_Terminate();
        printf("Total active %u/%u chunks, clips %u overruns %u\n",valid,chunks,clip,over);
    }
    knob(dev,seconds);
    libusb_close(dev);libusb_exit(ctx);return 0;
err:
    fprintf(stderr,"PortAudio error %s\n",Pa_GetErrorText(e));return 6;
}
