# ESP32 SRAM-PUF Final Configuration & Phase-2 Engineering Recommendations

## 1. Operating Threshold Assessment & Selection

The experimental dataset thoroughly evaluated four candidate stability thresholds: $99.00\%$, $99.50\%$, $99.90\%$, and $99.99\%$.

### Multi-Metric Decision Matrix

| Threshold | Retained Bits (A+C) | Usable Device-Varying Bits (A+C) | Genuine Mean HD (%) | Impostor Mean HD (%) | Distribution Separation (%) | Impostor / Genuine Ratio | 4 KiB (32,768-bit) Feasibility |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **99.00%** | 69,310 bits | 68,888 bits | 0.0864% | 49.2550% | 49.1686% | 570.1x | **Comfortably Supported (2.10x)** |
| **99.50%** | **52,910 bits** | **52,587 bits** | **0.0418%** | **49.2182%** | **49.1764%** | **1,177.5x** | **OPTIMAL / COMFORTABLY SUPPORTED (1.60x)** |
| **99.90%** | 31,946 bits | 31,749 bits | 0.0078% | 49.2091% | 49.2013% | 6,308.9x | Marginal (96.9% of 4 KiB; 3.87 KiB usable) |
| **99.99%** | 22,367 bits | 22,234 bits | 0.0000% | 49.1644% | 49.1644% | $\infty$ | Unsupported for 4 KiB (supports up to 2.71 KiB) |

---

### Recommended Primary Configuration: $\ge 99.50\%$

- **Justification:**
  1. **Substantial Entropy Surplus for 4 KiB Response:** Yields **52,587 usable device-varying bits** in combined PUF-A+C, providing a **60.5% safety overhead** above the 32,768 bits needed for a 4 KiB response. Even in PUF-A alone, it yields 43,747 usable bits (33.5% overhead).
  2. **Exceptional Inherent Reliability:** Retains a genuine intra-device Bit Error Rate (BER) of only **$0.0418\%$** (1 bit flip per 2,392 bits). At this error rate, light BCH or polar error-correcting codes require minimal parity syndrome data.
  3. **High Spatial Uniqueness & Separation:** Inter-device HD remains high at **$49.22\%$**, maintaining an impostor-to-genuine separation ratio of **$1,177.5\times$**.

### Recommended Secondary / Alternative Configurations

- **High-Capacity Mode ($\ge 99.00\%$):** Recommended if the application requires generating large key stores or extensive challenge-response pair (CRP) tables. Provides **68,888 usable bits** (2.1x 4 KiB) with a very manageable raw BER of $0.086\%$.
- **Ultra-Reliability Mode ($\ge 99.90\%$):** Recommended for compact cryptographic keys (e.g., 256-bit AES or 512-bit Ed25519) where zero helper data or minimal error correction is preferred. Yields **31,749 usable bits** with an almost negligible BER of $0.0078\%$ (1 flip per 12,800 bits).

---

## 2. PUF Response Size & Region Architecture Assessment

### Feasibility of a 4 KiB (32,768-bit) PUF Response

1. **PUF-A Alone (80 KiB Raw SRAM):**
   - At $99.00\%$: 57,316 usable bits $\to$ **Supported (175% of target)**.
   - At $99.50\%$: 43,747 usable bits $\to$ **Supported (133% of target)**.
   - At $99.90\%$: 26,414 usable bits $\to$ **Insufficient for full 4 KiB (80.6% of target)**.
2. **PUF-C Alone (16 KiB Raw SRAM):**
   - At all thresholds (3,709 to 11,572 usable bits) $\to$ **Insufficient for 4 KiB alone**. PUF-C functions best as an auxiliary entropy pool or for dedicated key storage.
3. **Combined PUF A + C (96 KiB Raw SRAM):**
   - At $99.50\%$: 52,587 usable bits $\to$ **Fully and comfortably supported**.

---

## 3. Phase-2 Cryptographic Authentication Architecture

To transition this research from an offline empirical study into a production-grade embedded security subsystem, the following 6-stage hardware/software architecture is recommended:

```mermaid
graph TD
    subgraph Enrollment_Phase [One-Time Factory Enrollment]
        E1[Capture K=100 Startup Readings] --> E2[Compute Bit Stability & Generate Bit Mask]
        E2 --> E3[Extract Reference Key R_enroll]
        E3 --> E4[Fuzzy Extractor: Generate Helper Data / Syndrome W]
        E4 --> E5[Store Bit Mask & Helper Data W in Public NVM / Server]
    end

    subgraph Field_Authentication [Real-Time Mutual Authentication]
        F1[Deep-Sleep Wakeup / Power-On] --> F2[Read Raw SRAM Startup State]
        F2 --> F3[Apply Bit Mask]
        F3 --> F4[Fuzzy Extractor: Reconstruct Key K using Helper Data W]
        F4 --> F5[Server Issues Nonce Challenge C]
        F5 --> F6[Compute Response = HMAC-SHA256(K, C)]
        F6 --> F7[Server Verifies HMAC Response]
    end
```

### Key Engineering Steps for Phase 2 Implementation

1. **Firmware Helper Data Generation (Fuzzy Extractor):**
   - Implement a 2-stage Fuzzy Extractor: `Gen(R) -> (Key, HelperData)` and `Rep(R', HelperData) -> Key`.
   - Utilize a lightweight BCH code (e.g., $BCH(255, k, t)$) or Golay code capable of correcting $t=3$ to $t=5$ errors per 255-bit block (sufficient for $BER \le 0.5\%$).
2. **Cryptographic Entropy Smoothing:**
   - Apply HKDF (RFC 5869) or SHA-256 over the error-corrected PUF response to eliminate residual correlation and generate full-entropy 256-bit symmetric keys.
3. **Hardware-Accelerated Crypto Engine:**
   - Bind the derived key directly to the ESP32 hardware AES/HMAC peripheral (`esp_crypto_lock`), ensuring the key is never exposed in plain RAM or flash memory.
4. **Environmental Stress Testing:**
   - Execute thermal chamber tests ($-40^\circ\text{C}$ to $+85^\circ\text{C}$) and supply voltage droop tests ($3.0\text{V}$ to $3.6\text{V}$) to quantify worst-case BER under hostile operational conditions.
