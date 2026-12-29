// Minimaler Ersatz für die Arduino-Umgebung, nur für die Displayvorschau am PC
#pragma once
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#ifdef __cplusplus
extern "C" {
#endif
uint32_t millis(void);
#ifdef __cplusplus
}
#include <string>
struct String : std::string {
  using std::string::string; String() {} String(const std::string& s) : std::string(s) {}
};
struct EspStub { uint32_t getFreeHeap() { return 148 * 1024; } };
extern EspStub ESP;
#endif
