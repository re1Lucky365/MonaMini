/* Draw a recognizable RGB test on the ILI9486, or put tty1 on that LCD. */
#include <errno.h>
#include <fcntl.h>
#include <linux/fb.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

static unsigned int channel(unsigned int level, struct fb_bitfield field)
{
    return field.length ? ((level * ((1u << field.length) - 1) / 255u) << field.offset) : 0;
}

int main(int argc, char **argv)
{
    if (argc != 3 || (strcmp(argv[1], "bars") && strcmp(argv[1], "tty1"))) return 2;
    int index = -1, consumed = 0;
    if (sscanf(argv[2], "/dev/fb%d%n", &index, &consumed) != 1 ||
        index < 0 || (size_t)consumed != strlen(argv[2])) return 2;
    char path[96], name[80] = {0};
    snprintf(path, sizeof path, "/sys/class/graphics/fb%d/name", index);
    FILE *fp = fopen(path, "r");
    if (!fp || !fgets(name, sizeof name, fp) || !strstr(name, "ili9486")) {
        fputs("Expected an ILI9486 framebuffer.\n", stderr);
        return 1;
    }
    fclose(fp);
    int fd = open(argv[2], O_RDWR);
    if (fd < 0) { perror(argv[2]); return 1; }
    if (!strcmp(argv[1], "tty1")) {
        struct fb_con2fbmap map = { .console = 1, .framebuffer = (unsigned int)index };
        if (ioctl(fd, FBIOPUT_CON2FBMAP, &map) < 0 ||
            ioctl(fd, FBIOGET_CON2FBMAP, &map) < 0 || map.framebuffer != (unsigned int)index) {
            perror("map tty1"); return 1;
        }
        return 0;
    }
    struct fb_var_screeninfo v;
    struct fb_fix_screeninfo f;
    if (ioctl(fd, FBIOGET_VSCREENINFO, &v) || ioctl(fd, FBIOGET_FSCREENINFO, &f)) {
        perror("framebuffer geometry"); return 1;
    }
    if (!(v.bits_per_pixel == 16 || v.bits_per_pixel == 32) ||
        (v.xres != 480 && v.xres != 320) || v.xres * v.yres != 480u * 320u ||
        v.red.length > 8 || v.green.length > 8 || v.blue.length > 8 || v.transp.length > 8)
        return 1;
    size_t bytes = v.bits_per_pixel / 8;
    size_t end = ((size_t)v.yoffset + v.yres - 1) * f.line_length + ((size_t)v.xoffset + v.xres) * bytes;
    if (end > f.smem_len) return 1;
    uint8_t *fb = mmap(NULL, f.smem_len, PROT_READ|PROT_WRITE, MAP_SHARED, fd, 0);
    if (fb == MAP_FAILED) { perror("mmap"); return 1; }
    static const uint8_t colors[][3] = {{255,0,0},{0,255,0},{0,0,255}};
    for (unsigned int y = 0; y < v.yres; y++) {
        for (unsigned int x = 0; x < v.xres; x++) {
            const uint8_t *c = colors[x * 3 / v.xres];
            uint32_t p = channel(c[0],v.red) | channel(c[1],v.green) |
                         channel(c[2],v.blue) | channel(255,v.transp);
            memcpy(fb + ((size_t)v.yoffset+y)*f.line_length + ((size_t)v.xoffset+x)*bytes, &p, bytes);
        }
    }
    msync(fb, f.smem_len, MS_SYNC);
    usleep(350000);
    munmap(fb, f.smem_len);
    close(fd);
    printf("Wrote red, green and blue bars to %s (%ux%u).\n", argv[2], v.xres, v.yres);
    return 0;
}
