# Evidência — JUnit `CoreLogicTest` (execução anterior registrada no disco)

**Classificação:** VERIFIED (arquivo existente) · **Não** reexecutado nesta análise — `gradlew test --offline` falhou no ambiente desta sessão com `java.io.IOException: Unable to establish loopback connection` (ver `14_TESTING_AND_REGRESSION.md`).

- Fonte: `build/test-results/test/TEST-dev.dotopia.CoreLogicTest.xml` (não versionado; gerado pelo Gradle)
- SHA-256 do XML original: `92dae80c11a400cd0b1a990ce1977b8e4c7a2f9d467c7f199f9b0245be55bdac`
- Sanitização: `hostname` substituído por `REDACTED`. Nada mais alterado; `system-out`/`system-err` vazios.

```xml
<testsuite name="dev.dotopia.CoreLogicTest" tests="7" skipped="0" failures="0" errors="0" timestamp="2026-12-09T13:02:30.863Z" hostname="REDACTED" time="0.197">
  <testcase name="cleansWhisperMarkers()" classname="dev.dotopia.CoreLogicTest" time="0.012"/>
  <testcase name="fullQueueIsRejectedWithoutRemembering()" classname="dev.dotopia.CoreLogicTest" time="0.007"/>
  <testcase name="eventsAreOrderedAndWindowed()" classname="dev.dotopia.CoreLogicTest" time="0.002"/>
  <testcase name="requestIdIsIdempotentPerSession()" classname="dev.dotopia.CoreLogicTest" time="0.0"/>
  <testcase name="twoDotsHaveSeparateRequestIds()" classname="dev.dotopia.CoreLogicTest" time="0.002"/>
  <testcase name="parsesAndValidatesActions()" classname="dev.dotopia.CoreLogicTest" time="0.007"/>
  <testcase name="longPollWakesOnPublishAndTimesOut()" classname="dev.dotopia.CoreLogicTest" time="0.151"/>
</testsuite>
```

Limite: o XML é de 2026-12-09; o commit analisado (`f0c7447`) pode ser posterior ao build. Não há como provar, só com este arquivo, que os testes passam no HEAD atual. **Reexecutar** antes de qualquer mudança (`13_DEVELOPMENT_SETUP.md`).
