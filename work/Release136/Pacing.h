#pragma once
#include <cstdint>

namespace frontend {
// Graphics drivers can accept VSync and still return immediately. Pace
// the whole iteration (including a blocking Present), never the simulation.
class VSyncPacer {
    using Ns = std::uint64_t;
    static constexpr Ns period = 1'000'000'000ULL / 60;
    Ns deadline;
public:
    explicit VSyncPacer(Ns start) : deadline(start) {}
    Ns afterPresent(Ns now) {
        deadline += period;
        if (deadline > now) return deadline - now;
        // Don't repay a stall by submitting a burst of old frames.
        if (now - deadline >= period / 2) deadline = now;
        return 0;
    }
};
}

