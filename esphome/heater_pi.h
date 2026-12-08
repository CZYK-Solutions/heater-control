// One step of the PI controller, see docs/algorithms/pi.md.
//
// Plain C++ without ESPHome, so tests/pi_test.cpp can run it against the
// cases in tests/pi.yaml. power_controller.yaml includes it.
#pragma once

#include <algorithm>
#include <cmath>

namespace heater_control {

struct PiStep {
  float integral;  // The integral after this step, in %.
  float request;   // The power request in %, or NAN for no request.
  float integral_error = NAN;  // What the integral added up this step, in °C.
};

inline float pi_clamp(float value, float low, float high) {
  return std::max(low, std::min(value, high));
}

// integral: before this step, in %. error: target minus room, in °C.
// dt_minutes: since the previous step. active: false resets and asks nothing.
// integral_error: what the integral adds up, in °C; NAN (the default) is the
// error itself. A setup can pass something else here to try its own integral.
// available: the % the heater can deliver now, as its driver reports it
// (lower while a guard holds it back); NAN (the default) is unknown.
// slope: how fast the room warms, in °C per minute; NAN (the default) is
// unknown. horizon: minutes to look ahead; 0 (the default) is off. With both,
// the integral adds up the predicted error, error - slope * horizon, unless
// integral_error is passed.
inline PiStep pi_step(float integral, float error, float dt_minutes, bool active,
                      float kp, float ki, float minimum, float integral_error = NAN,
                      float available = NAN, float slope = NAN, float horizon = 0.0f) {
  if (!active || std::isnan(error)) return {0.0f, NAN, NAN};
  if (std::isnan(integral_error)) {
    const bool predict = !std::isnan(slope) && !std::isnan(horizon) && horizon > 0.0f;
    integral_error = predict ? error - slope * horizon : error;
  }
  // Anti-windup: while the request already reaches what the heater can deliver,
  // the integral does not grow; it may still shrink.
  const bool saturated = !std::isnan(available) && kp * error + integral >= available;
  if (!(saturated && integral_error > 0.0f)) {
    integral += ki * integral_error * dt_minutes;
  }
  // The integral alone never asks for less than 0 or more than 100 %.
  integral = pi_clamp(integral, 0.0f, 100.0f);
  return {integral, pi_clamp(kp * error + integral, minimum, 100.0f), integral_error};
}

}  // namespace heater_control
