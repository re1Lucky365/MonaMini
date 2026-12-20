#include <fcntl.h>
#include <linux/fb.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    if (argc != 3) return 2;
    int fd = open(argv[1], O_RDWR);
    FILE *image = fopen(argv[2], "rb");
    struct fb_fix_screeninfo fix;
    struct fb_var_screeninfo var;
    if (fd < 0 || !image || ioctl(fd, FBIOGET_FSCREENINFO, &fix) ||
        ioctl(fd, FBIOGET_VSCREENINFO, &var)) return 1;
    if (strncmp(fix.id, "ili9486", 7) || var.xres != 480 || var.yres != 320 ||
        var.bits_per_pixel != 16 || var.red.offset != 11 || var.green.offset != 5 ||
        var.blue.offset != 0 || var.red.length != 5 || var.green.length != 6 ||
        var.blue.length != 5 || var.xoffset || var.yoffset ||
        fix.line_length < 960 || (size_t)319 * fix.line_length + 960 > fix.smem_len) return 1;

    uint8_t *fb = mmap(NULL, fix.smem_len, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (fb == MAP_FAILED) return 1;
    for (unsigned row = 0; row < 320; ++row) {
        if (fread(fb + row * (size_t)fix.line_length, 1, 960, image) != 960) return 1;
    }
    if (fgetc(image) != EOF || ferror(image) || msync(fb, fix.smem_len, MS_SYNC)) return 1;
    usleep(450000);
    munmap(fb, fix.smem_len);
    fclose(image);
    close(fd);
    puts("All 320 flower rows written to the ILI9486.");
    return 0;
}
