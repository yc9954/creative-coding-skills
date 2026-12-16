/* Reference runs through libltc (apt install libltc-dev; LGPL-3, linked dynamically) used by
 * timecode_sync.py to cross-check its own LTC encoder/decoder. Our code, three modes:
 *   ltc_ref decode APV            < s16le mono   -> one line per frame: off_start off_end HH MM SS FF df reverse bits
 *   ltc_ref encode RATE FPS STD HH MM SS FF N    -> u8 samples on stdout, "bits" lines on stderr
 *   ltc_ref incr FPS STD DF HH MM SS FF N        -> N successive timecodes from ltc_frame_increment
 * STD: 0 = 525/60 (30 fps family), 1 = 625/50 (25 fps), 3 = film 24. */
#include <ltc.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void bits(const LTCFrame *f, char *out) {
  const unsigned char *b = (const unsigned char *)f;
  for (int k = 0; k < 80; k++) out[k] = '0' + ((b[k / 8] >> (k % 8)) & 1);
  out[80] = 0;
}

int main(int argc, char **argv) {
  if (argc < 2) return 2;
  char bs[81];
  if (!strcmp(argv[1], "decode") && argc == 3) {
    LTCDecoder *d = ltc_decoder_create(atoi(argv[2]), 64);
    short buf[1024]; size_t n; ltc_off_t pos = 0; LTCFrameExt fe; SMPTETimecode t;
    while ((n = fread(buf, sizeof(short), 1024, stdin)) > 0) {
      ltc_decoder_write_s16(d, buf, n, pos); pos += n;
      while (ltc_decoder_read(d, &fe)) {
        ltc_frame_to_time(&t, &fe.ltc, 0); bits(&fe.ltc, bs);
        printf("%lld %lld %02d %02d %02d %02d %d %d %s\n", fe.off_start, fe.off_end, t.hours, t.mins,
               t.secs, t.frame, fe.ltc.dfbit, fe.reverse, bs);
      }
    }
    ltc_decoder_free(d); return 0;
  }
  if (!strcmp(argv[1], "encode") && argc == 10) {
    double rate = atof(argv[2]), fps = atof(argv[3]); int std = atoi(argv[4]), n = atoi(argv[9]);
    LTCEncoder *e = ltc_encoder_create(rate, fps, std, 0);
    SMPTETimecode t; memset(&t, 0, sizeof t); strcpy(t.timezone, "+0000");
    t.hours = atoi(argv[5]); t.mins = atoi(argv[6]); t.secs = atoi(argv[7]); t.frame = atoi(argv[8]);
    ltc_encoder_set_timecode(e, &t);
    ltcsnd_sample_t *out = malloc(ltc_encoder_get_buffersize(e)); LTCFrame f;
    for (int i = 0; i < n; i++) {
      ltc_encoder_get_frame(e, &f); bits(&f, bs); fprintf(stderr, "%s\n", bs);
      ltc_encoder_encode_frame(e);
      int len = ltc_encoder_copy_buffer(e, out); fwrite(out, 1, len, stdout);
      ltc_encoder_inc_timecode(e);
    }
    free(out); ltc_encoder_free(e); return 0;
  }
  if (!strcmp(argv[1], "incr") && argc == 10) {
    int fps = atoi(argv[2]), std = atoi(argv[3]), n = atoi(argv[9]);
    SMPTETimecode t; memset(&t, 0, sizeof t); strcpy(t.timezone, "+0000");
    t.hours = atoi(argv[5]); t.mins = atoi(argv[6]); t.secs = atoi(argv[7]); t.frame = atoi(argv[8]);
    LTCFrame f; ltc_frame_reset(&f); ltc_time_to_frame(&f, &t, std, 0); f.dfbit = atoi(argv[4]);
    for (int i = 0; i < n; i++) {
      ltc_frame_to_time(&t, &f, 0); printf("%02d:%02d:%02d:%02d\n", t.hours, t.mins, t.secs, t.frame);
      ltc_frame_increment(&f, fps, std, 0);
    }
    return 0;
  }
  return 2;
}
