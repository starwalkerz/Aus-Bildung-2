# Test results — Cognitive Instruction Engine 0.2.0

Executed locally with Python 3.13.

```text
16 passed
```

Coverage includes:
- cognitive-load estimate responds to prior knowledge;
- direct-instruction progression requires step evidence;
- formative/assisted work does not count toward mastery;
- duplicate item attempts do not create extra independent evidence;
- mastery requires distinct episode cycle IDs, not distinct days;
- episode learning must precede questioning;
- episode evidence thresholds and repeatable episodes;
- aggregate criteria require multiple episode cycles and unique items;
- one criterion cannot compensate for another;
- all nine criteria must pass before aggregate closure;
- classroom rotation, Show Call, No Opt Out, retrieval, quiz planning and Bildung behavior.

The standalone example also executed successfully.

The test suite verifies software behavior. It does not establish that the
chosen evidence thresholds are universally optimal pedagogical constants.
