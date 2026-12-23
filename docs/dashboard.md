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

## Policy panel

The lower **Policy evidence** panel lists local filenames separately from the search state. With a dashboard-only restoration, expect a pending panel with no search form. After the [offline build](policy_rag.md), reload the page and select **Search pages**. Clear **Include related wording and reviewed scans** if present. Check these behaviors with the original index.

1. Confirm **READY**, five PDFs and 997 of 1,366 pages indexed. Expand **Local files** for the inventory.
2. Select **Rain gardens**. The first excerpt opens automatically. Check the urban flooding source, PDF page 78, then expand **Citation details** for the filename, offsets, chunk ID and digests. Use the CLI to resolve the ID in the current snapshot.
3. Edit the query. The previous excerpts should clear. Search for `orbital banana telescope`. Expect a no-match message and no previous result.
4. Confirm the replay date, trigger and model score have stayed the same. A search cannot change them.

The interface renders passage contents as plain text. A failed verification hides the form on reload. A change detected during search clears the results and prompts a recheck. Search uses the current local document versions for all replay dates. It makes no assertion about which edition applied on a historical day.

## Ask locally

With the [reviewed Ollama model](ollama_integration.md) available, switch from **Search pages** to **Ask locally**. Choose the rain garden example and press **Ask**. The application sends the question and local candidate statements to the loopback model only on submission. A cold start can take longer than a warm query.

- Check that the full submitted question appears above the quoted answer. Expand **Citation details** for the original PDF name, page, character range and IDs. Open **Verification record** for the audit ID, check time and snapshot. A model call also records the runtime and model digest.
- **Supported · exact quote** reports a source match. Evaluate relevance and current applicability separately. A possible disagreement lists alternatives without a preferred answer.
- Try `What is my live risk?`. The result should decline the request. An abstention can have a verification record even if the model was never contacted.
- Changing the question or mode clears the previous answer and invalidates late responses. The field can scroll horizontally while typing. Completed questions wrap above the result.
- A missing model leaves **Search pages** usable. The pipeline status `ON_DEMAND` indicates that the model is checked on request. The `READY` chip indicates the verified search snapshot. If a policy mode detects missing or changed evidence, it clears earlier results and shows `RECHECK`. A successful request against the restored snapshot returns the chip to `READY`. A model outage alone leaves the snapshot status unchanged. The model's availability can be checked separately with `scripts/policy_answer.py status`.

## Explain a policy passage

1. Select **Explain**, choose an example or enter a short document question, then press **Explain**. Choosing an example fills the field. Only submission sends it to local Ollama. Avoid personal information. The private record can retain generated wording even when the application withholds it.
2. Read the notice above the result. An **AI explanation** shows a separate status and expandable source for each statement. The original wording appears by default on a released claim. Select the title to collapse it. Equal sentences share a card with separate sources. **Citation details** identifies the quote. **Verification record** identifies the generated claim, model, snapshot, review and audit ID.
3. A **Draft withheld** panel displays the source and reason for each failed check without the generated text. A possible conflict opens the alternative passages. Missing evidence can produce a notice and a record with no source cards. A technical failure shows a notice without a new result.
4. Edit the question or switch modes during a request. Old results clear and a late response must stay hidden. The server may still finish the submitted request and save its local record. The rainfall score, replay date and trigger stay unchanged.

**Supported · automated** on an explanation is an automated judgment against its cited text. The same model drafts and reviews. Current applicability remains unverified. See the [review guide](policy_explanations.md) before relying on the archive.

## Reviewed scans and Cross-check

After [building the supplement](policy_quality.md), reload the page. The option **Include related wording and reviewed scans** appears on **Search pages**. The reference count becomes 1,014 searchable pages including 17 reviewed scans. With the option cleared, the original count is 997. A failed supplement check leaves the verified original search usable. The panel checks model availability on demand.

1. Try `Tamil Nadu revenue divisions taluks villages`. Check for **Reviewed OCR · table · search only** on PDF page 2. The scan is a selected region. Check the source before interpreting the table.
2. Search for `Which ministries work together on flood insurance?`. The displayed partial match identifies the missing word. A partial result is a lead for reading.
3. Select **Cross-check** and ask the rain gardens question in the [walkthrough](policy_quality.md). The count reflects the 997 native pages. Open the evidence and **Verification record**. Review both model identifiers, the quotation, second-reader status, match type and comparisons.
4. If any required check rejects the draft, the generated text is hidden. A source passage may remain visible. A warning about current conditions stops before inference. Editing or changing modes clears stale results. Equal claims are displayed together with distinct citations. Repeated wording need not come from independent original reporting.

The live review used 390 × 844 and 1,440 × 940 viewports. It checked a released result, withheld draft, two citations for one statement, a scope refusal and the original Explain action. The current-risk response was unchanged.
