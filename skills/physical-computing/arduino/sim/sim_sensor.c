// Runs an Arduino Uno firmware (ATmega328P, 16 MHz) in simavr with no board attached.
// Feeds analog pin A0 a known voltage over time and logs what the firmware does:
//   "ADC <cycle> <millivolts>" each time the firmware starts an ADC conversion (analogRead),
//   "TX <cycle> <byte>"        each byte the firmware sends on UART0 (Serial.write).
// Usage: sim_sensor <firmware.elf> <seconds> > log.txt
// The A0 signal: 1000 mV until 0.5 s, 4000 mV until 1.0 s, then 2500 + 2000*sin(2*pi*2*(t-1)) mV.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <simavr/sim_avr.h>
#include <simavr/sim_elf.h>
#include <simavr/avr_uart.h>
#include <simavr/avr_adc.h>

#define F_CPU 16000000UL
static avr_t *avr;
static avr_irq_t *adc0;

static double a0_mv(double t) {
  if (t < 0.5) return 1000.0;
  if (t < 1.0) return 4000.0;
  return 2500.0 + 2000.0 * sin(2.0 * M_PI * 2.0 * (t - 1.0));
}

static void on_uart(struct avr_irq_t *irq, uint32_t value, void *param) {
  printf("TX %llu %u\n", (unsigned long long)avr->cycle, value & 0xFF);
}

static void on_adc_trigger(struct avr_irq_t *irq, uint32_t value, void *param) {
  double t = (double)avr->cycle / F_CPU;
  uint32_t mv = (uint32_t)lround(a0_mv(t));
  printf("ADC %llu %u\n", (unsigned long long)avr->cycle, mv);
  avr_raise_irq(adc0, mv);
}

int main(int argc, char **argv) {
  if (argc != 3) { fprintf(stderr, "usage: sim_sensor <firmware.elf> <seconds>\n"); return 2; }
  elf_firmware_t fw;
  memset(&fw, 0, sizeof fw);
  if (elf_read_firmware(argv[1], &fw)) { fprintf(stderr, "cannot read %s\n", argv[1]); return 1; }
  strcpy(fw.mmcu, "atmega328p");
  fw.frequency = F_CPU;
  avr = avr_make_mcu_by_name(fw.mmcu);
  if (!avr) { fprintf(stderr, "no atmega328p core in simavr\n"); return 1; }
  avr_init(avr);
  avr_load_firmware(avr, &fw);
  avr->vcc = avr->avcc = avr->aref = 5000;   // Uno: AVCC = 5 V is the default analog reference

  uint32_t flags = 0;                          // keep UART bytes off simavr's own stdout echo
  avr_ioctl(avr, AVR_IOCTL_UART_GET_FLAGS('0'), &flags);
  flags &= ~AVR_UART_FLAG_STDIO;
  avr_ioctl(avr, AVR_IOCTL_UART_SET_FLAGS('0'), &flags);
  avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_UART_GETIRQ('0'), UART_IRQ_OUTPUT), on_uart, NULL);

  adc0 = avr_io_getirq(avr, AVR_IOCTL_ADC_GETIRQ, ADC_IRQ_ADC0);
  avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_ADC_GETIRQ, ADC_IRQ_OUT_TRIGGER), on_adc_trigger, NULL);

  avr_cycle_count_t end = (avr_cycle_count_t)(atof(argv[2]) * F_CPU);
  int state = cpu_Running;
  while (avr->cycle < end && state != cpu_Done && state != cpu_Crashed) state = avr_run(avr);
  fprintf(stderr, "stopped at cycle %llu, state %d\n", (unsigned long long)avr->cycle, state);
  return state == cpu_Crashed ? 1 : 0;
}
