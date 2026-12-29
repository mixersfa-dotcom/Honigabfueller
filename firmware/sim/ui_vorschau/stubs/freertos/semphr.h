#pragma once
typedef void* SemaphoreHandle_t;
inline void xSemaphoreTake(SemaphoreHandle_t,int){}
inline void xSemaphoreGive(SemaphoreHandle_t){}
