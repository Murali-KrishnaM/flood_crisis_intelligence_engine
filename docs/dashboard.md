# Dashboard acceptance guide

Open `/` with the preserved project settings. The trigger card should identify `phase1_demo_v1` and the meter legend should show 0.10, 0.15 and 0.18. The score is displayed as a rounded percentage. The linear meter saturates at CRITICAL and deduplicates equal HIGH and trigger ticks. The API supplies severity and activation.

1. Jump to the first recorded trigger. Check 2022-11-04 and 3 / 3 days.
2. Move the slider to 2024-10-13. Check HIGH and ACTIVE.
3. Open `/?profile=legacy_trigger_v1`. Return to the same date and check BELOW_HIGH, CLEAR and 0 / 3 days. The score is unchanged.
4. Open `/?profile=missing`. Check DEGRADED, no threshold labels and a disabled jump button. The independent rainfall chart should still load.

The URL selection travels with current, history, replay and system-status requests. Use the [API](flask_api.md) to inspect exact scores. The station diagram is schematic. A historical trigger is neither a present condition nor an operational warning.

## Observation checks

Under the demo profile, select 7 February 2023. NIOT should show an excluded daily value of −0.2 and two flagged hourly readings. Select 7 April 2023 and confirm the Cholavaram water-level review notice.

On 5 December 2023, enter 12:00 in **Reservoir cutoff**. Four reservoirs should show withheld measurements. The control uses the source clock without timezone conversion. **Day end** clears the limit and shows the 23:30 observations. A change stops playback. Late responses from earlier requests are ignored.

The control affects only the reservoir panel. The score and station totals are daily. Physical units remain unverified. The rainfall chart displays available-station means using eligible measurements.
