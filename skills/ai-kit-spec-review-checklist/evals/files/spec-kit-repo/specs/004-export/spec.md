# Export design

## Components and flow

The export service reads the report and hands CSV bytes to the download handler.
The handler returns an error when export fails; it does not return partial output.

## Verification

Integration tests exercise successful downloads and failed exports.
