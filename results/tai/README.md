# Vietnamese audio retrieval benchmark transcripts

These are 600 ASR transcript JSON files from 20 Vietnamese recordings, six audio conditions, and five models. `runs/gpu/` contains Whisper small, Whisper large-v3, Whisper large-v3-turbo, and the CTranslate2 conversion of PhoWhisper-medium. `runs/cpu/` contains Vietnamese Zipformer 30M INT8.

| Condition | Audio |
| --- | --- |
| C0 | Clean mono audio |
| C1 | Speech babble at 10 dB SNR |
| C2 | Speech babble at 0 dB SNR |
| C3 | Telephone-band audio sampled at 8 kHz |
| C4 | Approximately 7.5% of the signal muted in short gaps |
| C5 | Speech babble at 5 dB SNR, C4 gaps, and 24 kbps MP3 |

Use each file's `processor.model` and `condition` to select the transcript. Index `segments[].text` and carry over `source_id`, `start_seconds`, and `end_seconds`. Match a retrieval result to gold evidence by recording ID and overlap on the recording timeline. Segment boundaries vary by model and condition. Zipformer segment windows are estimated from token start times.

`VV34-0030_C5_whisper-small.json` and `VV34-0156_C1_whisper-small.json` have `review_timestamps` status. See `timestamp_issues` in each file before using its affected text as timed evidence.

The recordings come from *ViVoice-34: Vietnamese Speech Dataset from 34 Provinces* (2026), published by the ViVoice-34 dataset contributors as `anonymous-vivoice34`. The files here are model-generated transcriptions of selected recordings after the audio processing described above. [Source dataset](https://huggingface.co/datasets/anonymous-vivoice34/ViVoice34) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
