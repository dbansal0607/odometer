# Judge questions

| Question | Answer |
| --- | --- |
| 1. What is the manufacturer selling? | CNC Care Pro is monthly monitoring and maintenance with usage-based overage. |
| 2. Who pays whom? | Dubai Precision Works pays Precision CNC India through the manufacturer's Stripe account. Both names are fictional. |
| 3. What would a buyer pay for? | Service coverage with a checkable price. The buyer can retain the opening checkpoint and verify the final usage claim. |
| 4. Why add anything to Stripe Billing? | A meter accepts reported events. Odometer determines which controller readings are admissible before sending those events. |
| 5. How does this compare with an IoT dashboard? | The product ties authenticated counter evidence to a frozen contract and to an explicitly reconciled financial invoice. |
| 6. What is the revenue model? | The illustrated merchant earns service fees. A per-machine software license is a possible Odometer business model. No platform fee or market validation is claimed. |
| 7. Which part is simulated? | The machine, operating clock and organizations. Signatures, verification, persistence and pricing execute real code. |
| 8. Can two clicks bill the same reading twice? | The period lock, unique sequence and nonce constraints, and identical-hash replay check prevent a second acceptance. |
| 9. What happens offline? | The controller keeps its own cumulative count. Reconnection can recover a plausible delta within the contract's maximum gap. |
| 10. Can someone sign 30 operating hours in one hour? | Even with a valid signature, counter growth exceeding elapsed observed time fails validation. |
| 11. Can a compromised controller lie plausibly? | Yes. Physical attestation, commissioning controls and independent sensing would address this separate risk. |
| 12. Why Ed25519? | A gateway can sign a small canonical record. A buyer can verify it offline with the enrolled public key. |
| 13. What does the chain catch? | An edited intermediate record changes its digest and the next link. The verifier also checks signatures, sequences, nonces, boundaries and the opening anchor. |
| 14. Who could rewrite the database? | A privileged database owner. Ordinary API access lacks evidence update, delete and truncate privileges. An independently retained checkpoint protects the buyer's comparison. |
| 15. Where is the private key? | On the private gateway volume. The browser and billing API receive the public identity and signed envelopes. |
| 16. What if I replace both the proof and its key? | Verification requires a separately trusted enrollment checkpoint. A replacement bundle fails against the original checkpoint. |
| 17. Why count seconds but sell minutes? | Individual short bursts accumulate accurately. Only the final period delta is rounded down to whole minutes. |
| 18. Why exactly $43.50? | $30.00 covers 600 minutes. The remaining 270 minutes at $0.05 add $13.50. All arithmetic uses integers. |
| 19. What distinguishes missing evidence from zero use? | Zero use needs authenticated, equal counters at both boundaries. Missing boundaries block close. |
| 20. Can changing the price alter historic bills? | Each period stores its immutable contract fingerprint. A new contract record is separate from the frozen period. |
| 21. Why send 870 minutes to Stripe? | The contract includes 600. Sending only 270 would prevent a direct comparison between the meter and all verified usage. |
| 22. Why can synchronization stay pending? | Stripe processes meter events asynchronously. The app polls a minute-aligned interval for the isolated customer before releasing the draft. |
| 23. What happens if a send times out? | The outbox retains its identifier, first attempt and retry window. Ambiguous work moves to review rather than acquiring a new charge identity. |
| 24. Is this a native subscription invoice? | The implemented route uses a real sum meter and manually composed draft. Native subscription billing would require validating timing and finalization control in this account. |
| 25. Can a checkout redirect mark it paid? | Payment state requires a signed Stripe event, a matching retrieved invoice, and matching succeeded card payment allocations. |
| 26. What about a stale payment failure? | A failure can change an open finalized invoice. A failure arriving after a verified paid state cannot regress it. |
| 27. Can this settle money in India today? | The demo operates in an approved test environment. Live eligibility, service details, export onboarding and applicable account permissions need separate validation. |
| 28. Will this handle a factory fleet? | The current deployment handles one enrolled machine and period. Per-device partitioning, tenant isolation, key lifecycle and load testing are production work. |
| 29. How do you reset a demo? | Use a fresh isolated Compose project with new volumes and a unique period ID. Its Stripe customer and invoice mapping are independent of prior runs. |
| 30. What is verified today? | The preserved showcase (`in_1Uli218ey68in3P0AXq4KOKF`) verified 870 real Stripe Billing Meter minutes, a $43.50 controlled-close invoice, a hosted test Visa (`4242`) payment, and a signed `invoice.paid` webhook, while a separate fresh staging run is ready for live demonstration. |
| 31. Why do `127.0.0.1` operator controls work without login while public links ask for a password? | Public deployments restrict mutating operator controls with HTTP Basic auth while leaving Buyer View and offline file verification (`Verify files`) publicly accessible for independent judge inspection. |
