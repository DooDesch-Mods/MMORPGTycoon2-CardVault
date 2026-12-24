#include "effects.h"
#include <iostream>
#include <stdexcept>

int main() {
    auto check = [](bool okay, const char* what) { if (!okay) throw std::runtime_error(what); };
    using namespace vault::fx;
    try {
        check(once(-0.1, 20, 8) == -1 && once(0, 20, 8) == 0 && once(0.36, 20, 8) == 7 && once(0.4, 20, 8) == -1, "one-shot strip");
        check(loop(0, 10, 8) == 0 && loop(0.75, 10, 8) == 7 && loop(0.85, 10, 8) == 0, "endless strip");
        const int expected[]{0, 1, 2, 1, 0, 1};
        for (int i = 0; i < 6; ++i) check(breathe(i + 0.5, 1, 3) == expected[i], "breathing strip");
        check(cascade(-1, 0.03, 10) == 0 && cascade(0, 0.03, 10) == 1 && cascade(0.31, 0.03, 10) == 10, "row cascade");
        check(cascade(0, 0, 10) == 10 && cascade(0, 0.03, 0) == 0, "row cascade limits");
        check(typed("Druid", 0, 10).empty() && typed("Druid", 0.3, 10) == "Dru" && typed("Druid", 9, 10) == "Druid", "typed text");
        check(typed("W\xc3\xa4" "chter", 0.2, 10) == "W" && typed("W\xc3\xa4" "chter", 0.3, 10) == "W\xc3\xa4", "typed text splits a character");
        for (int count = 1; count <= 10; ++count) for (int target = 0; target < count; ++target) {
            auto pick = roll(count, target);
            check(pick.row(pick.end()) == target && pick.row(99) == target, "roll misses its target");
            int previous = -1;
            for (double at = 0; at < pick.end(); at += 0.001) {
                auto row = pick.row(at), hop = pick.hop(at);
                check(row >= 0 && row < count && hop >= previous && hop <= previous + 1, "roll skips a hop");
                previous = hop;
            }
            check(!pick.done(pick.end()) && pick.done(pick.end() + 0.3), "roll ends at the wrong time");
        }
        auto pick = roll(10, 3);
        check(pick.hops[1] - pick.hops[0] < pick.hops.back() - pick.hops[pick.hops.size() - 2], "roll does not slow down");
        check(pick.end() < 2, "roll takes too long");
    } catch (const std::exception& error) { std::cerr << "error: " << error.what() << '\n'; return 1; }
    std::cout << "effects ok\n";
}
