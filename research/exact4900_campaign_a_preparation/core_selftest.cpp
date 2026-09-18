#include "campaign_a_core.hpp"
#include <iostream>
using namespace campaign_a;
template<class F> void rejects(F action) {
    bool caught = false;
    try { action(); } catch (const std::exception&) { caught = true; }
    require(caught, "negative control incorrectly accepted");
}
int main(int argc, char** argv) {
    require(argc == 2, "output directory required");
    fs::path out = fs::absolute(argv[1]); new_directory(out);
    Ledger a(out / "six.jsonl", "CORE_UNIT_MOCK_ONLY", "spec", "none");
    rejects([&] { a.reserve_tx(-1, true); });
    require(a.attempts() == 0, "invalid RX state consumed TX");
    a.reserve_tx(-1, false);
    rejects([&] { a.reserve_tx(1, true); });
    for (int i = 0; i < 5; ++i) a.reserve_tx(i, true);
    rejects([&] { a.reserve_tx(5, true); });
    require(a.attempts() == 6, "seventh TX changed budget");
    a.finish(true, "mock only");
    rejects([&] { a.reserve_tx(5, true); });
    rejects([&] { Ledger again(out / "six.jsonl", "CORE_UNIT_MOCK_ONLY", "changed", "changed"); });
    Ledger failed(out / "failed.jsonl", "CORE_UNIT_MOCK_ONLY", "spec", "none");
    failed.reserve_tx(-1, false); failed.finish(false, "ambiguous trigger failure");
    rejects([&] { failed.reserve_tx(0, true); });
    Ledger stopped(out / "signal.jsonl", "CORE_UNIT_MOCK_ONLY", "spec", "none");
    interrupted = 1;
    rejects([&] { stopped.reserve_tx(-1, false); });
    require(stopped.attempts() == 0, "interrupted TX consumed budget");
    exclusive_text(out / "PASS.json", "{\"status\":\"PASS\",\"scope\":\"CORE_UNIT_ONLY\",\"checks\":10,\"hardware_access\":false}\n");
    std::cout << "CORE_UNIT_PASS\n";
}
