#include "ch32v_it.h"
#include "los_interrupt.h"

#if !defined(CH58x)

INT_STACK_IRQ_HANDLER(NMI_Handler)
{
    HalIntEnter();
    while(1)
    {

    }

    HalIntExit();
}

INT_STACK_IRQ_HANDLER(HardFault_Handler)
{

  HalIntEnter();

  printf("mcause:%08x\r\n", (unsigned) __get_MCAUSE());
  printf("mtval:%08x\r\n", (unsigned) __get_MTVAL());
  printf("mepc:%08x\r\n", (unsigned) __get_MEPC());

  while (1)
  {
  }
  HalIntExit();
}
#endif