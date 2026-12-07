// Runs the C++ PI step (esphome/heater_pi.h) for tests/pi_check.py.
//
// stdin: "kp ki min integral" on the first line, then one step per line:
// "error dt active". stdout per step: "integral request" (request "nan" for
// no request).
#include <cstdio>

#include "../esphome/heater_pi.h"

int main() {
  float kp, ki, minimum, integral;
  if (std::scanf("%f %f %f %f", &kp, &ki, &minimum, &integral) != 4) return 2;
  float error, dt;
  int active;
  while (std::scanf("%f %f %d", &error, &dt, &active) == 3) {
    const auto step = heater_control::pi_step(integral, error, dt, active != 0, kp, ki, minimum);
    integral = step.integral;
    std::printf("%.6f %.6f\n", integral, step.request);
  }
  return 0;
}
