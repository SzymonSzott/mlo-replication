#ifndef E2E_ARP_H
#define E2E_ARP_H

#include "ns3/internet-module.h"
#include "ns3/network-module.h"
#include "ns3/applications-module.h"
#include "ns3/wifi-module.h"
#include <iostream>

// Populate explicit AP/STA neighbors without querying a multi-channel device's
// GetChannel(). This excludes ARP discovery; it does not establish Wi-Fi BA.
inline void
PopulateE2eArp(const ns3::Ipv4InterfaceContainer& ap,
               const ns3::Ipv4InterfaceContainer& stations)
{
    auto populate = [](const ns3::Ipv4InterfaceContainer& owner, uint32_t i,
                       const ns3::Ipv4InterfaceContainer& peer, uint32_t j) {
        auto [ip, index] = owner.Get(i);
        auto [peerIp, peerIndex] = peer.Get(j);
        auto cache = ns3::DynamicCast<ns3::Ipv4L3Protocol>(ip)->GetInterface(index)->GetArpCache();
        auto entry = cache->Lookup(peer.GetAddress(j));
        if (!entry)
        {
            entry = cache->Add(peer.GetAddress(j));
        }
        entry->SetMacAddress(peerIp->GetNetDevice(peerIndex)->GetAddress());
        entry->MarkPermanent();
    };
    for (uint32_t i = 0; i < stations.GetN(); ++i)
    {
        populate(ap, 0, stations, i);
        populate(stations, i, ap, 0);
    }
}

// Use a separate UDP port/TID-0 flow to establish association and BA before
// the measured traffic. All result collectors must exclude port 49000.
inline void
WarmUpE2e(const ns3::Ipv4InterfaceContainer& ap,
          const ns3::Ipv4InterfaceContainer& stations, double measurementStart,
          bool retryWarmup = false)
{
    using namespace ns3;
    NS_ABORT_MSG_IF(measurementStart < 1.0, "BA warm-up requires startupGuard >= 1 second");
    auto [apIp, apIndex] = ap.Get(0);
    auto apMac = DynamicCast<WifiNetDevice>(apIp->GetNetDevice(apIndex))->GetMac();
    for (uint32_t i = 0; i < stations.GetN(); ++i)
    {
        auto [staIp, staIndex] = stations.Get(i);
        auto device = DynamicCast<WifiNetDevice>(staIp->GetNetDevice(staIndex));
        UdpServerHelper server(49000);
        auto receiver = server.Install(staIp->GetObject<Node>());
        receiver.Start(Seconds(0));
        receiver.Stop(Seconds(measurementStart));
        UdpClientHelper client(stations.GetAddress(i), 49000);
        client.SetAttribute("MaxPackets", UintegerValue(256));
        client.SetAttribute("PacketSize", UintegerValue(1500));
        client.SetAttribute("Interval", TimeValue(MicroSeconds(100)));
        auto sender = client.Install(apIp->GetObject<Node>());
        sender.Start(Seconds(measurementStart * 0.5));
        sender.Stop(Seconds(measurementStart * 0.75));
        // Give a failed ADDBA negotiation fresh traffic after the default
        // 200 ms retry timeout. Keep the final half-second clear for draining.
        if (retryWarmup)
        {
            NS_ABORT_MSG_IF(measurementStart < 2.0, "Retry warm-up requires startupGuard >= 2 seconds");
            for (double offset : {0.25, 0.50})
            {
                auto retry = client.Install(apIp->GetObject<Node>());
                retry.Start(Seconds(measurementStart * 0.5 + offset));
                retry.Stop(Seconds(measurementStart * 0.5 + offset + 0.10));
            }
        }
        Simulator::Schedule(Seconds(measurementStart), [apMac, device]() {
            auto staMac = DynamicCast<StaWifiMac>(device->GetMac());
            auto agreement = apMac->GetQosTxop(AC_BE)->GetBaManager()->GetAgreementAsOriginator(
                Mac48Address::ConvertFrom(device->GetAddress()), 0);
            bool ready = staMac->IsAssociated() && agreement && agreement->get().IsEstablished();
            std::cout << "Startup state: associated=" << staMac->IsAssociated()
                      << " baPresent=" << static_cast<bool>(agreement)
                      << " baEstablished=" << (agreement && agreement->get().IsEstablished())
                      << "\n";
            std::cout << "Startup BA ready: " << ready << " peer=" << device->GetAddress() << "\n";
            NS_ABORT_MSG_IF(!ready, "Association/BA not ready at measurement start");
        });
    }
}
#endif
