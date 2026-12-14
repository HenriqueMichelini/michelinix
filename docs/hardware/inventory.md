# Field inventory

Field status is unknown for all three nodes. The [original context](../PROJECT_CONTEXT.md#3-hardware-inventory) preserves the catalog and historical references. [ENG-001](../../tasks/ENG-001.md) owns the field survey.

| Observation | `acer` | `toshiba` | `galaxy-m31` |
| --- | --- | --- | --- |
| Availability and condition of device, battery, connectors and cooling | Unknown | Unknown | Unknown |
| Confirmed model or variant | Unknown | Unknown | Unknown |
| CPU, ISA and userspace ABI | Unknown | Unknown | Unknown |
| Core topology and observed frequency (MHz) | Unknown | Unknown | Unknown |
| Installed and idle available RAM (MiB), module type and usable slots where observable | Unknown | Unknown | Unknown |
| Swap and zram (MiB) | Unknown | Unknown | Unknown |
| Installed and free storage (GiB), medium and health | Unknown | Unknown | Unknown |
| OS, kernel, benchmark runtime and versions | Unknown | Unknown | Unknown |
| Wired interface type, negotiated rate (Mbit/s), USB mode where relevant | Unknown | Unknown | Unknown |
| Idle CPU load and observation duration | Unknown | Unknown | Unknown |
| Temperature (°C), sensor and load condition | Unknown | Unknown | Unknown |
| Power source, charger availability and charge state under the observed condition | Unknown | Unknown | Unknown |

## Wired path readiness

[N0](../PROJECT_CONTEXT.md#51-topologies-to-compare) is the minimum-cost candidate topology. Record which equipment is on hand before selecting a path.

| Check | Field status |
| --- | --- |
| Router or switch model, spare LAN ports, available Ethernet cables and node placement | Unknown |
| Acer and Toshiba Ethernet links and negotiated rates | Unknown |
| USB data cable and compatible phone charging arrangement | Unknown |
| M31 USB tethering support and permitted TCP directions when Wi-Fi and mobile data are off | Unknown |
| M31 TCP tunnel direction and required Acer hop if testing an existing `adb reverse` setup | Unknown |
| Actual path evidence, including the active interfaces and any gateway, routing or NAT limits | Unknown |

## Recording observations

1. Use the logical node IDs above. Check the physical availability and condition of each device before collecting active readings. Follow the [hardware preparation guidance](../PROJECT_CONTEXT.md#33-mandatory-inventory-before-assuming-capacity).
2. Use available read-only commands or device settings. The context lists candidates for Linux and Android. Record the fields needed for the survey and redact serial numbers, MAC addresses, public IPs, credentials and unrelated diagnostic output.
3. For each observation, record date and time (with zone), node or path, field, observed value and unit, tool and version, and relevant load, power or connection conditions. Use `Unknown` for pending observations and `Unavailable` with a reason for inaccessible readings. Link the redacted evidence below and update the affected cell.
4. Record each laptop link and the phone path independently. For a measured wired run, corroborate the actual path with interface and route evidence. Establish end-to-end reachability with a successful exchange on the confirmed interface. Keep topology or device changes outside the read-only survey.

## Field evidence

Pending field observations. Add concise, dated observations with references to their source as they become available.
