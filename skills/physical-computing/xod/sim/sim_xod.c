// Runs the XOD threshold-dimmer firmware (transpiled to C++, compiled for an Uno) in simavr.
// A0 gets a triangle: 0 -> 5000 mV over the first second, back to 0 mV at 2 s.
// Each time the firmware starts an ADC conversion it prints
//   "ADC <cycle> <millivolts fed> <TCCR1A> <OCR1A> <PORTB>"
// with the register values at that moment, i.e. what the previous loop() wrote for the previous reading.
// D9 = PB1 = OC1A (Timer1 PWM, enabled by COM1A1 in TCCR1A), D13 = PB5.
// Usage: sim_xod <firmware.elf> <seconds> > log.txt
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <simavr/sim_avr.h>
#include <simavr/sim_elf.h>
#include <simavr/avr_adc.h>

#define F_CPU 16000000UL
// ATmega328P data-space addresses (datasheet register summary)
#define REG_PORTB 0x25
#define REG_TCCR1A 0x80
#define REG_OCR1AL 0x88
#define REG_OCR1AH 0x89

static avr_t *avr;
static avr_irq_t *adc0;

static double a0_mv(double t) {
  if (t < 1.0) return 5000.0 * t;
  if (t < 2.0) return 5000.0 * (2.0 - t);
  return 0.0;
}

static void on_adc_trigger(struct avr_irq_t *irq, uint32_t value, void *param) {
  double t = (double)avr->cycle / F_CPU;
  uint32_t mv = (uint32_t)lround(a0_mv(t));
  unsigned ocr = avr->data[REG_OCR1AL] | (avr->data[REG_OCR1AH] << 8);
  printf("ADC %llu %u %u %u %u\n", (unsigned long long)avr->cycle, mv,
         avr->data[REG_TCCR1A], ocr, avr->data[REG_PORTB]);
  avr_raise_irq(adc0, mv);
}

int main(int argc, char **argv) {
  if (argc != 3) { fprintf(stderr, "usage: sim_xod <firmware.elf> <seconds>\n"); return 2; }
  elf_firmware_t fw;
  memset(&fw, 0, sizeof fw);
  if (elf_read_firmware(argv[1], &fw)) { fprintf(stderr, "cannot read %s\n", argv[1]); return 1; }
  strcpy(fw.mmcu, "atmega328p");
  fw.frequency = F_CPU;
  avr = avr_make_mcu_by_name(fw.mmcu);
  if (!avr) { fprintf(stderr, "no atmega328p core in simavr\n"); return 1; }
  avr_init(avr);
  avr_load_firmware(avr, &fw);
  avr->vcc = avr->avcc = avr->aref = 5000;
  adc0 = avr_io_getirq(avr, AVR_IOCTL_ADC_GETIRQ, ADC_IRQ_ADC0);
  avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_ADC_GETIRQ, ADC_IRQ_OUT_TRIGGER), on_adc_trigger, NULL);
  avr_cycle_count_t end = (avr_cycle_count_t)(atof(argv[2]) * F_CPU);
  int state = cpu_Running;
  while (avr->cycle < end && state != cpu_Done && state != cpu_Crashed) state = avr_run(avr);
  fprintf(stderr, "stopped at cycle %llu, state %d\n", (unsigned long long)avr->cycle, state);
  return state == cpu_Crashed ? 1 : 0;
}
