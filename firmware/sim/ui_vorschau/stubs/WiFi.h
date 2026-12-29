#pragma once
#define WIFI_OFF 0
struct WiFiStub { void mode(int) {} };
extern WiFiStub WiFi;
