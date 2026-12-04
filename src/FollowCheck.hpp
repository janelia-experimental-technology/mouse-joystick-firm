// The encoder follow check: is the mechanism going where the ramp generator
// is sending it?
//
// The ramp generator has no idea when it has run out of mechanism. `XACTUAL`
// advancing while `X_ENC` does not is how this board notices an end stop, a
// held lever, a stall or a dead encoder, and the far end of the lever's travel
// has no switch, so there this is the only detector. `TmcMotion` feeds it one
// snapshot of the two registers every ten polls while a leg is in flight.
//
// Arduino-free, so the rule can be held by host tests
// (`test/native/test_follow`), which replay a recorded stall.
//
// THE RULE
//
// Commanded travel is judged in windows of `kFollowWindowMicrosteps` (200,
// 1.4 deg, about 16 encoder counts), so acceleration from standstill and the
// encoder's 12.8 microstep quantum cannot trip it. A window in which the
// encoder covered less than `kFollowFractionMin` of the commanded travel has
// failed, and `kFollowFailuresToFault` consecutive failed windows are a
// fault. After a driver enable the first `kFollowGraceMicrosteps` of commanded
// travel are not judged (the rotor's snap to the electrical angle, board 4,
// 2026-10-02). The window persists across moves on purpose: see `seed()`.
//
// THE RATIO IS SIGNED, SINCE 2026-12-04
//
// Until then the ratio's absolute value was compared, so that an encoder wired
// for the opposite sense would read as "following at -1.0" on the bench
// console. In this build that let a stalled motor reset its own fault count.
// Measured on the desk rig (pcb v1.0 unit C, the left station,
// `evidence/2026-12-04-0924-deskrig-travel-35-stall/`): a lever driven into
// its far stop at 36 deg/s stands still while the field runs on, and when
// the field is two full steps (3.6 deg) ahead the rotor drops back one
// electrical cycle, 3.5 deg off the stop, and is dragged into the stop again
// over the next 3.6 deg. The window that holds the drop-back has a large
// negative ratio; it passed, the count restarted, and the fault then waited
// for the second stall phase: in four of six stalls 10.2 to 10.7 deg of
// commanded travel past the stop, 0.29 s, the lever having hit it twice,
// against 2.9 and 3.7 deg in the other two.
//
// Travel against the command is the opposite of following, so such a window
// now fails. With that a stall is a fault no later than the window that holds
// the first drop-back: the window after the lever stops is flat, and the next
// is either flat too or holds the drop-back.
//
// A window can still read negative once without a stall: a lever the animal
// moved while it was parked (the driver holds with 0.07 A and reports
// nothing) puts that displacement into the first window of the next move.
// That is one failed window, the next one is honest, and one is not a fault.
//
// `MotionSetup::moveTo()`, the bench console's blocking move, still reports
// the absolute ratio: there it is a wiring diagnostic for a person.

#pragma once

#include <stdint.h>

#include "Conversions.hpp"

namespace mouse_joystick {

class FollowCheck {
public:
  // Start a window at these readings of XACTUAL and X_ENC.
  //
  // Called ONLY where `XACTUAL` is written out from under the check -- the
  // homing datum, a compliance resync, and bus bring-up -- and deliberately NOT
  // per move.
  //
  // Found on hardware 2026-09-03: re-seeding at every move meant the window
  // restarted before it could ever reach its 200 microstep evaluation
  // threshold, so ANY move smaller than 1.4 deg was never follow-checked at
  // all. A walk toward the mechanical stop in 0.25 deg steps (36 microsteps
  // each) pushed the motor against it repeatedly with no detection, while the
  // same walk in 2 deg steps faulted correctly. Small commanded moves are
  // exactly what a trial does, so this was a stall detector that switched
  // itself off for the normal case.
  //
  // Letting the window persist across moves is what makes accumulated
  // commanded travel the thing being checked. Between moves the encoder
  // catches up, the ratio comes out near 1, and the window resets itself;
  // against a stop the commanded side keeps growing while the measured side
  // does not.
  void seed(int32_t position, int32_t encoder) {
    window_position_ = position;
    window_encoder_ = encoder;
  }

  // The driver was just enabled and the frames resynced: the first degree of
  // commanded travel from here is not judged. Armed per enable, not per move:
  // a walk in small steps toward a stop must stay checked after the first
  // degree (hardware, 2026-09-03).
  void armGrace() {
    grace_ = true;
    failures_ = 0;
  }

  // One snapshot, XACTUAL and X_ENC read together, while a leg is in flight.
  // False means the mechanism is not following and the caller faults.
  bool following(int32_t position, int32_t encoder) {
    const int32_t commanded = position - window_position_;
    const int32_t magnitude = (commanded < 0) ? -commanded : commanded;
    if (grace_) {
      if (magnitude < conversions::kFollowGraceMicrosteps) {
        return true;
      }
      // The snap never enters a measurement: the window restarts where the
      // grace ends.
      grace_ = false;
      window_position_ = position;
      window_encoder_ = encoder;
      failures_ = 0;
      return true;
    }
    if (magnitude < conversions::kFollowWindowMicrosteps) {
      return true; // not enough commanded travel to judge yet
    }
    const int32_t measured = encoder - window_encoder_;
    // Signed: positive when the encoder went the way it was sent.
    ratio_ = static_cast<float>(measured) / static_cast<float>(commanded);
    window_position_ = position;
    window_encoder_ = encoder;
    if (ratio_ >= conversions::kFollowFractionMin) {
      failures_ = 0;
      return true;
    }
    // One window below the fraction is a warning; the fault needs the next
    // one too (2026-10-02). A real stop fails both.
    ++failures_;
    return failures_ < conversions::kFollowFailuresToFault;
  }

  // The last judged window: measured over commanded travel, signed.
  float lastRatio() const { return ratio_; }
  // Consecutive failed windows so far.
  uint8_t failures() const { return failures_; }

private:
  int32_t window_position_ = 0;
  int32_t window_encoder_ = 0;
  float ratio_ = 0.0f;
  bool grace_ = false;   // first degree after an enable not judged
  uint8_t failures_ = 0; // consecutive windows below the fraction
};

} // namespace mouse_joystick
