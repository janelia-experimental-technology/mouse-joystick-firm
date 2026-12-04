// Host tests for the encoder follow check in src/FollowCheck.hpp: the rule
// that decides a lever has met a stop, a hand or a stall.
//
// The rule ran only on the board until 2026-12-04, when a lever driven into
// its far stop on the desk rig showed that a stalled rotor dropping back a
// pole could pass for following
// (evidence/2026-12-04-0924-deskrig-travel-35-stall/). These tests hold the
// rule against that recording, against a model of the same drop-back at every
// window phase, and against the things in normal running that must NOT be
// faults: lost motion on a reversal, a lever moved while parked, the rotor's
// snap after an enable.
//
// Positions are microsteps, 142.2 to the degree, as XACTUAL and X_ENC are.
// The firmware takes a snapshot every 10 ms: 51 microsteps of commanded
// travel at the 36 deg/s every host move runs at.

#include <unity.h>

#include "Conversions.hpp"
#include "FollowCheck.hpp"

using mouse_joystick::FollowCheck;
using namespace mouse_joystick::conversions;

void setUp(void) {}
void tearDown(void) {}

namespace {

constexpr int32_t kSnapshotStep = 51;   // 10 ms at 36 deg/s
constexpr int32_t kEncoderQuantum = 13; // one count, 12.8 microsteps
constexpr int32_t kPolePitch = 4 * kMicrostepsPerFullStep; // 1024, 7.2 deg

int32_t quantized(int32_t microsteps) {
  return (microsteps / kEncoderQuantum) * kEncoderQuantum;
}

// The rule as it stood before 2026-12-04, kept here only so that the tests
// can show what the recording and the model did to it: the same windows, the
// ratio's absolute value compared.
class UnsignedRule {
public:
  void seed(int32_t position, int32_t encoder) {
    window_position_ = position;
    window_encoder_ = encoder;
  }
  bool following(int32_t position, int32_t encoder) {
    const int32_t commanded = position - window_position_;
    const int32_t magnitude = (commanded < 0) ? -commanded : commanded;
    if (magnitude < kFollowWindowMicrosteps) {
      return true;
    }
    float ratio = static_cast<float>(encoder - window_encoder_) /
                  static_cast<float>(commanded);
    if (ratio < 0.0f) {
      ratio = -ratio;
    }
    window_position_ = position;
    window_encoder_ = encoder;
    if (ratio >= kFollowFractionMin) {
      failures_ = 0;
      return true;
    }
    ++failures_;
    return failures_ < kFollowFailuresToFault;
  }

private:
  int32_t window_position_ = 0;
  int32_t window_encoder_ = 0;
  uint8_t failures_ = 0;
};

// A lever driven in the negative direction into a stop at `stop`, the motor
// as a stepper is: the rotor stands at the stop while the field runs on,
// drops back one electrical cycle when the field is two full steps ahead,
// follows the field into the stop again, and so on. Returns the commanded
// travel past the stop at which `rule` faults, or -1 if it never does within
// `limit` microsteps past it.
template <typename Rule>
int32_t overtravelAtFault(Rule &rule, int32_t start, int32_t stop,
                          int32_t limit) {
  rule.seed(start, start);
  for (int32_t position = start - kSnapshotStep; position > stop - limit;
       position -= kSnapshotStep) {
    int32_t encoder = position;
    if (position < stop) {
      const int32_t lead = (stop - position) % kPolePitch;
      // Within two full steps of a stable point the rotor is at the stop;
      // past that it sits one cycle behind the field until that reaches the
      // stop too.
      encoder = (lead < kPolePitch / 2) ? stop : position + kPolePitch;
      if (encoder < stop) {
        encoder = stop;
      }
    }
    if (!rule.following(position, quantized(encoder))) {
      return stop - position;
    }
  }
  return -1;
}

} // namespace

void test_a_free_move_follows(void) {
  // The whole commandable travel, the encoder a steady 30 microsteps behind
  // and quantized: never a failed window.
  FollowCheck follow;
  follow.seed(0, 0);
  const int32_t far = degreesToMicrosteps(kTravelLoDeg);
  for (int32_t position = -kSnapshotStep; position > far;
       position -= kSnapshotStep) {
    TEST_ASSERT_TRUE(follow.following(position, quantized(position + 30)));
    TEST_ASSERT_EQUAL_UINT8(0, follow.failures());
  }
  TEST_ASSERT_FLOAT_WITHIN(0.15f, 1.0f, follow.lastRatio());
}

void test_a_stop_without_a_drop_back_faults_on_the_second_flat_window(void) {
  // The encoder simply stops. The window in which it stops may pass; the next
  // two cannot. So: at least two windows of commanded travel past the stop,
  // at most three and the snapshot granularity.
  FollowCheck follow;
  const int32_t stop = -4000;
  follow.seed(0, 0);
  int32_t fault_at = 0;
  for (int32_t position = -kSnapshotStep; position > stop - 2000;
       position -= kSnapshotStep) {
    const int32_t encoder = (position > stop) ? position : stop;
    if (!follow.following(position, quantized(encoder))) {
      fault_at = stop - position;
      break;
    }
  }
  TEST_ASSERT_TRUE(fault_at >= 2 * kFollowWindowMicrosteps - kSnapshotStep);
  TEST_ASSERT_TRUE(fault_at <= 3 * (kFollowWindowMicrosteps + kSnapshotStep));
}

void test_the_stall_recorded_on_the_desk_rig(void) {
  // left_survey.log of 2026-12-04, the move from -35 toward -75 into the stop
  // at -54.4 deg: `status` every 20 ms, xactual and angle in degrees, from
  // 2 deg before the stop to the FAULT the board raised at xactual -65.06.
  // The drop-back is the three samples after -57.389.
  static const float trace[][2] = {
      {-52.481f, -52.474f}, {-53.177f, -53.191f}, {-53.902f, -53.916f},
      {-54.584f, -54.366f}, {-55.266f, -54.366f}, {-55.983f, -54.366f},
      {-56.672f, -54.366f}, {-57.389f, -54.366f}, {-58.071f, -53.374f},
      {-58.760f, -50.850f}, {-59.442f, -52.924f}, {-60.124f, -53.283f},
      {-60.848f, -53.916f}, {-61.530f, -54.366f}, {-62.248f, -54.366f},
      {-63.295f, -54.366f}, {-63.998f, -54.366f}, {-64.695f, -54.366f},
      {-65.060f, -54.366f},
  };
  const size_t n = sizeof(trace) / sizeof(trace[0]);

  FollowCheck follow;
  UnsignedRule before;
  follow.seed(degreesToMicrosteps(trace[0][0]),
              degreesToMicrosteps(trace[0][1]));
  before.seed(degreesToMicrosteps(trace[0][0]),
              degreesToMicrosteps(trace[0][1]));
  float fault_now = 0.0f;
  float fault_before = 0.0f;
  for (size_t i = 1; i < n; ++i) {
    const int32_t position = degreesToMicrosteps(trace[i][0]);
    const int32_t encoder = degreesToMicrosteps(trace[i][1]);
    if (fault_now == 0.0f && !follow.following(position, encoder)) {
      fault_now = trace[i][0];
    }
    if (fault_before == 0.0f && !before.following(position, encoder)) {
      fault_before = trace[i][0];
    }
  }
  // The old rule on these samples: nothing until the second stall phase, as
  // the board did (it faulted between the last two samples).
  TEST_ASSERT_TRUE(fault_before != 0.0f);
  TEST_ASSERT_TRUE(fault_before < -63.0f);
  // The signed rule: by the window that holds the drop-back, under 5.5 deg of
  // commanded travel past the stop instead of 10.7.
  TEST_ASSERT_TRUE(fault_now != 0.0f);
  TEST_ASSERT_TRUE(fault_now > -59.9f);
}

void test_a_drop_back_cannot_reset_the_count_at_any_window_phase(void) {
  // The stepper model at every phase of the windows against the stop. The
  // signed rule faults within one stall phase and the window after it; the
  // unsigned one could be carried into the next cycle, 7.2 deg later, which
  // is what the desk rig showed in four stalls of six.
  const int32_t stop = -7700; // about -54 deg
  int32_t worst_now = 0;
  int32_t worst_before = 0;
  for (int32_t offset = 0; offset < kFollowWindowMicrosteps + kSnapshotStep;
       offset += 3) {
    FollowCheck follow;
    UnsignedRule before;
    const int32_t now = overtravelAtFault(follow, -offset, stop, 8000);
    const int32_t was = overtravelAtFault(before, -offset, stop, 8000);
    TEST_ASSERT_TRUE(now > 0);
    TEST_ASSERT_TRUE(was > 0);
    if (now > worst_now) {
      worst_now = now;
    }
    if (was > worst_before) {
      worst_before = was;
    }
  }
  // Two full steps of lead, then at most the rest of the window in flight
  // and one more: under 5.5 deg.
  TEST_ASSERT_TRUE(worst_now <=
                   kPolePitch / 2 + kFollowWindowMicrosteps + kSnapshotStep);
  TEST_ASSERT_TRUE(worst_now < degreesToMicrosteps(5.5f));
  // And the rule it replaces went into the second cycle at some phase.
  TEST_ASSERT_TRUE(worst_before > kPolePitch);
}

void test_travel_against_the_command_is_not_following(void) {
  // An encoder that runs the other way fails every window, where it used to
  // pass every one at "ratio 1.0".
  FollowCheck follow;
  follow.seed(0, 0);
  int32_t windows = 0;
  bool ok = true;
  for (int32_t position = -kSnapshotStep; ok && position > -2000;
       position -= kSnapshotStep) {
    const uint8_t failures_before = follow.failures();
    ok = follow.following(position, -position);
    if (follow.failures() != failures_before || !ok) {
      ++windows;
    }
  }
  TEST_ASSERT_FALSE(ok);
  TEST_ASSERT_EQUAL_INT(2, windows);
  TEST_ASSERT_TRUE(follow.lastRatio() < 0.0f);
}

void test_lost_motion_on_a_reversal_is_following(void) {
  // The worst lost motion on record, 0.99 deg on pcb v1.0 unit A (the PCB
  // bring-up log, 2026-10-06): the first 141 microsteps of a reversed move
  // show nothing on the encoder. The window they fall in still passes.
  FollowCheck follow;
  follow.seed(0, 0);
  const int32_t lost = degreesToMicrosteps(0.99f);
  for (int32_t position = kSnapshotStep; position < 3000;
       position += kSnapshotStep) {
    const int32_t encoder = (position > lost) ? position - lost : 0;
    TEST_ASSERT_TRUE(follow.following(position, quantized(encoder)));
    TEST_ASSERT_EQUAL_UINT8(0, follow.failures());
  }
}

void test_a_lever_moved_while_parked_costs_one_window_not_a_fault(void) {
  // The animal pushes a parked lever 3 deg toward the switch; the driver
  // holds with 0.07 A and nothing is commanded, so nothing is checked. The
  // next present then starts with that displacement inside its first window:
  // one failed window, and the following ones are honest.
  FollowCheck follow;
  follow.seed(0, 0);
  const int32_t displaced = degreesToMicrosteps(3.0f);
  uint8_t worst = 0;
  for (int32_t position = -kSnapshotStep; position > -3000;
       position -= kSnapshotStep) {
    TEST_ASSERT_TRUE(
        follow.following(position, quantized(position + displaced)));
    if (follow.failures() > worst) {
      worst = follow.failures();
    }
  }
  TEST_ASSERT_EQUAL_UINT8(1, worst);
  TEST_ASSERT_EQUAL_UINT8(0, follow.failures());
}

void test_the_first_degree_after_an_enable_is_not_judged(void) {
  // Board 4, 2026-10-02: the rotor snapped a degree the wrong way when the
  // coils came on. Nothing in the grace is judged, and the window restarts
  // where it ends, so the snap is in no measurement.
  FollowCheck follow;
  follow.seed(0, 0);
  follow.armGrace();
  int32_t position = 0;
  for (; position > -kFollowGraceMicrosteps + kSnapshotStep;
       position -= kSnapshotStep) {
    TEST_ASSERT_TRUE(follow.following(position, -position)); // wrong way
  }
  // From there the encoder follows, still a degree off where it began.
  const int32_t offset = -2 * position;
  for (; position > -2000; position -= kSnapshotStep) {
    TEST_ASSERT_TRUE(follow.following(position, quantized(position + offset)));
    TEST_ASSERT_EQUAL_UINT8(0, follow.failures());
  }
}

void test_a_walk_into_a_stop_in_small_steps_is_still_caught(void) {
  // 0.25 deg moves against a stop (hardware, 2026-09-03): no single move
  // commands a window, the window persists across them, and the twelfth step
  // completes the second flat one.
  FollowCheck follow;
  follow.seed(-4000, -4000);
  const int32_t step = degreesToMicrosteps(0.25f); // 35 microsteps
  int steps = 0;
  bool ok = true;
  while (ok && steps < 40) {
    ++steps;
    ok = follow.following(-4000 - steps * step, -4000);
  }
  TEST_ASSERT_FALSE(ok);
  TEST_ASSERT_EQUAL_INT(12, steps);
}

int main(int, char **) {
  UNITY_BEGIN();
  RUN_TEST(test_a_free_move_follows);
  RUN_TEST(test_a_stop_without_a_drop_back_faults_on_the_second_flat_window);
  RUN_TEST(test_the_stall_recorded_on_the_desk_rig);
  RUN_TEST(test_a_drop_back_cannot_reset_the_count_at_any_window_phase);
  RUN_TEST(test_travel_against_the_command_is_not_following);
  RUN_TEST(test_lost_motion_on_a_reversal_is_following);
  RUN_TEST(test_a_lever_moved_while_parked_costs_one_window_not_a_fault);
  RUN_TEST(test_the_first_degree_after_an_enable_is_not_judged);
  RUN_TEST(test_a_walk_into_a_stop_in_small_steps_is_still_caught);
  return UNITY_END();
}
