#ifndef E2E_PERCENTILES_H
#define E2E_PERCENTILES_H
#include "ns3/flow-monitor-module.h"
#include <vector>
#include <iostream>
#include <numeric>

inline void PrintE2ePercentiles(const std::vector<uint64_t>& bins, double width)
{
    const uint64_t total = std::accumulate(bins.begin(), bins.end(), uint64_t{0});
    for (int p : {50, 95, 99})
    {
        double value = 0;
        uint64_t cumulative = 0;
        const double target = total * p / 100.0;
        for (size_t i = 0; total && i < bins.size(); ++i)
        {
            if (bins[i] && cumulative + bins[i] >= target)
            {
                value = (i + (target - cumulative) / bins[i]) * width * 1000;
                break;
            }
            cumulative += bins[i];
        }
        std::cout << "DL Latency p" << p << ": " << value << " ms\n";
    }
}
#endif
