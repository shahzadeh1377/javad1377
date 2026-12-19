# GREEN DEFENSE — Gameplay polish phase 3

This phase builds on the cinematic animation and recorded-audio test branch.

## Included work

- **Tactical intelligence:** the battlefield shows the next scheduled enemy, its lane, estimated simulation-time arrival, and a grounded counter recommendation. The lane telegraph begins five seconds before the scheduled entry and becomes more prominent as the threat approaches.
- **Progression records:** stage victories are persisted locally. Best results prioritize remaining hearts, then clear time; stage-select cards and the result screen show those records. The save is limited to per-stage game statistics and is not transmitted.
- **Critical-state feedback:** the heart display receives a restrained pulse when only one core heart remains.
- **Instruction consistency:** the help screen points players to the forecast rather than giving one first-wave arrival time that does not apply to every stage.
- **Automated QA:** deterministic browser tests cover first-wave ETA, the five-second warning window, intermission forecasting, cleared-wave state, and best-record persistence.

No combat damage, health, enemy speed, costs, or authored wave timings are changed in this phase. The existing offline CC0 soundtrack and animation pipeline remains in place.
