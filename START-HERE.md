# DEX build kit

1. Open [Google AI Studio Build](https://aistudio.google.com/apps) and select **Android**. Open the existing Android project if there is one.
2. Paste [01-ANDROID-START.txt](prompts/01-ANDROID-START.txt). It contains the example and the original key layout. The first milestone uses fictional data and requires no paid service.
3. Use [the master plan](DEX_android_implementation_plan.md) for the complete behavior and acceptance criteria. Provide it or paste relevant sections as needed. Continue one milestone at a time with [02-ANDROID-NEXT.txt](prompts/02-ANDROID-NEXT.txt).
4. Use [03-COMPANION-SERVER.txt](prompts/03-COMPANION-SERVER.txt) in a separate server-capable workspace with the plan, contracts and examples. Start the server work once the initial demo is defined. Android Build mode does not host this service.
5. [04-EXTRACTION.txt](prompts/04-EXTRACTION.txt) is the analysis instruction for the backend. Do not put provider credentials or real customer transcripts in build prompts.

## Kit contents

- `contracts/lead-card.schema.json` validates the full internal five-section legacy view. `legacy-paths.json` lists the 70 original key paths. `interaction-delta.schema.json` validates proposed changes for the 22 core fields. Extend the field enum in code only for approved field versions. `custom-field.json` is a separate manager-defined extension.
- `examples/01–03` contain the original fictional events and model proposals. `04–05` are restricted internal outputs before and after time confirmation. `06` is the customer-safe invitation. `07` tests a metals-specific distinction. `08` defines expected states.
- Run `python -m pip install jsonschema` in a local Python 3.10+ virtual environment, then `python checks/verify.py` from the extracted kit. An IANA time-zone database is required. Install `tzdata` if the platform lacks it. The check validates the supplied examples and rejects selected malformed fixtures. It cannot test a future implementation or third-party service.
- The 20 release tests in section 14 are for the generated app and service. Require independent results from devices and provider test accounts before a pilot.

The ZIP contains a specification, prompts, schemas and synthetic tests. No APK, production backend, real credentials or live customer information is included.
