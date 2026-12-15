# Field inventory

Both laptops are pending physical inspection and compatible power adapters. The Galaxy M31 is available for phone-local experiments. The [original context](../PROJECT_CONTEXT.md#3-hardware-inventory) preserves the catalog and historical references. [ENG-001](../../tasks/ENG-001.md) owns the field survey.

| Observation | `acer` | `toshiba` | `galaxy-m31` |
| --- | --- | --- | --- |
| Availability and condition of device, battery, connectors and cooling | Physical inspection pending | Physical inspection pending | Available. Physical condition pending inspection. |
| Confirmed model or variant | Unknown | Unknown | Samsung Galaxy M31 `SM-M315F` |
| CPU, ISA and userspace ABI | Unknown | Unknown | Board platform `universal9611`, AArch64, Android `arm64-v8a` |
| Core topology and observed frequency (MHz) | Unknown | Unknown | Eight logical CPUs online. Core groups and frequency pending. |
| Installed and idle available RAM (MiB), module type and usable slots where observable | Unknown | Unknown | 5,572 MiB visible to the OS, with 2,774 MiB available immediately after the soak. Module and slot details unknown. |
| Swap and zram (MiB) | Unknown | Unknown | 4,096 MiB swap total and 3,530 MiB free after the soak. Backing type unverified. |
| Installed and free storage (GiB), medium and health | Unknown | Unknown | `/data` filesystem 111.9 GiB total and 103.2 GiB available. Medium and health unverified. |
| OS, kernel, benchmark runtime and versions | Unknown | Unknown | Android 12, kernel `4.14.113-25741823`, Termux Python 3.13.13 |
| Wired interface type, negotiated rate (Mbit/s), USB mode where relevant | Unknown | Unknown | USB authorized for ADB administration. USB networking and link rate pending. |
| Idle CPU load and observation duration | Unknown | Unknown | Unknown |
| Temperature (°C), sensor and load condition | Unknown | Unknown | Android battery sensor 28.8–29.5 °C across sampled points during the USB-powered screen-locked soak. |
| Power source, charger availability and charge state under the observed condition | Charger reported missing. Battery charge unknown. | Charger reported missing. Battery charge unknown. | Desktop USB power, charging from 58% to 62% over the screen-locked soak. Dedicated charger unverified. |

## Wired path readiness

[N0](../PROJECT_CONTEXT.md#51-topologies-to-compare) is the minimum-cost candidate topology. For [the first wired RTT experiment](../experiments/EXP-002.md), try `acer` ↔ `toshiba` through the existing router or switch once both Ethernet links and the peer route in each direction are confirmed. A phone path can be assessed separately.

| Check | Field status |
| --- | --- |
| Router or switch model, spare LAN ports, available Ethernet cables and node placement | Pending equipment confirmation. Check for two usable LAN ports and Ethernet cables that reach the laptops. |
| Acer and Toshiba Ethernet links and negotiated rates | Pending inspection and power for both laptops. On each, record the existing wired interface, carrier, negotiated rate and duplex. |
| USB data cable and compatible phone charging arrangement | The cable carried ADB data and power between the desktop and M31. Check power and data on the Acer before the wired trial. |
| M31 USB tethering support and permitted TCP directions when Wi-Fi and mobile data are off | Pending an authorized trial with the Acer. Record the USB interface and confirm each TCP direction. |
| M31 TCP tunnel direction and required Acer hop if testing an existing `adb reverse` setup | Desktop ADB confirmed for administration. Acer ADB authorization and the candidate phone application → Acer service tunnel await an authorized trial. |
| Actual path evidence, including the active interfaces and any gateway, routing or NAT limits | Pending peer access. On each laptop, check the route to its peer using the peer’s wired address and record the selected interface and any gateway with addresses redacted. |

## Recording observations

1. Use the logical node IDs above. Check the physical availability and condition of each device before collecting active readings. Follow the [hardware preparation guidance](../PROJECT_CONTEXT.md#33-mandatory-inventory-before-assuming-capacity).
2. Use available read-only commands or device settings. The context lists candidates for Linux and Android. Record the fields needed for the survey and redact serial numbers, MAC addresses, public IPs, credentials and unrelated diagnostic output.
3. For each observation, record date and time (with zone), node or path, field, observed value and unit, tool and version, and relevant load, power or connection conditions. Use `Unknown` for pending observations and `Unavailable` with a reason for inaccessible readings. Link the redacted evidence below and update the affected cell.
4. Record each laptop link and the phone path independently. For a measured wired run, corroborate the actual path with interface and route evidence. Establish end-to-end reachability with a successful exchange on the confirmed interface. Keep topology or device changes outside the read-only survey.

## Field evidence

### 2026-12-13 · Survey access

The owner reported that both laptop chargers are missing and both laptops need a physical inspection and cleaning before use. Battery, connector and cooling condition and laptop model and power-input labels are pending inspection. The first laptop link check is blocked until both laptops are cleared for use and have a compatible power source. Phone availability and access remain unconfirmed. No on-device readings were collected.

### 2026-12-15 · Galaxy M31 USB and runtime

The USB survey used `adb shell getprop` to confirm `SM-M315F`, Android 12 and `arm64-v8a`. The benchmark reported Android, AArch64 and Python 3.13.13 in Termux. The desktop supplied USB power and handled administration and report retrieval. Both TCP endpoints ran on the phone over IPv4 loopback. At 12:12–12:13 BRT, the four original trials verified all 100 persistent echoes and timed out during reconnect after 44–53 measured replies. A diagnostic located the timeout in `connect()`. The Acer path remains unmeasured.

At 12:21–12:51 BRT, the USB-powered phone verified all 1,800 echoes over one persistent IPv4 loopback connection at one 64-byte echo per second. The largest gap between requests was 1.004 seconds. USB observations showed the screen locked and the battery charging throughout the sampled checkpoints. The short foreground control verified 12 of 12 echoes. At 12:51 BRT, `uname`, CPU sysfs, `/proc/meminfo`, `df` and Android `dumpsys` supplied the post-run inventory readings above. These readings characterize the light loopback workload and the observed post-run state.

At 13:58–14:28 BRT, the phone verified all 1,800 echoes in a matched screen-on run using the same snapshot and USB power. Termux was in the foreground at every checkpoint. Median RTT was 2.95 ms with the screen on and 2.94 ms with the screen locked. The largest request gap with the screen on was 1.002 seconds. The screen-on battery readings ranged from 29.7 to 30.6 °C, with charge rising from 71% to 75%. Stay awake already covered USB power before the run, and its original value was verified afterward.
