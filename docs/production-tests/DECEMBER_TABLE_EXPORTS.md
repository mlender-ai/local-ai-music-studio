# December Table 파일별 검증표

[제작 회고와 미해결 과제로 돌아가기](DECEMBER_TABLE_PRODUCTION_REVIEW.md)

2026-12-13에 로컬 내보내기 폴더를 다시 읽었다. 아래 24개 행은 서로 다른 폴더의 대표 WAV다. 번호는 보고서의 **산출물 순번**이다. 한 폴더 안의 미리듣기, 보컬 단독, 개별 스템, MIDI, MP3, ALAC는 추가 버전으로 계산하지 않았다.

## 기준 파일

- 18번 반주가 사용자가 MP3로 지정한 연주다. 그 반주에 24번 폴더의 `Lead Vocal.wav`를 처음부터 0 dB로 더하면 24번 마스터가 된다.
- 01은 44.1 kHz, 02–24는 48 kHz다. 모두 24비트 PCM이다. 표에는 초 단위로 반올림한 재생 시간과 SHA-256 앞 16자리만 표시했다. 전체 해시는 아래에 있다.
- 폴더 열은 로컬 `outputs/exports/` 아래의 상대 이름이다. 저장소에는 공개용 검증 결과만 포함한다. WAV 파일과 내부 실행 기록은 로컬에 보관한다.

| 번호 | 폴더 | 대표 파일 | 초 | 파일 식별값 |
|---:|---|---|---:|---|
| 01 | `december-table` | December Table.wav | 212.125 | `a6f8b336a65709c4` |
| 02 | `december-table-native` | December Table - Native.wav | 303.952 | `79b1c15936f031ec` |
| 03 | `december-table-chorus-edit` | December Table - Chorus Edit.wav | 355.734 | `23cef8038ce37198` |
| 04 | `december-table-original-groove` | December Table - Original Groove.wav | 313.409 | `11c34cf9d411f5c1` |
| 05 | `december-table-restored` | December Table - Restored.wav | 303.952 | `3ff09a1accc5fdcc` |
| 06 | `december-table-continuous-outro` | December Table - Continuous Outro.wav | 303.952 | `e05e4b86a996066a` |
| 07 | `december-table-rising-phrase` | December Table - Rising Phrase.wav | 303.952 | `0ddd8c9d66122659` |
| 08 | `december-table-instrumental` | December Table - Instrumental.wav | 303.952 | `1d1b97f0b7dbd49f` |
| 09 | `december-table-clean-instrumental` | December Table - Clean Instrumental.wav | 303.952 | `7f20022b6beb21e6` |
| 10 | `december-table-original-performance` | December Table - Original Instrumental Denoised.wav | 303.952 | `c59cc8b969f1ad7a` |
| 11 | `december-table-original-vocal` | December Table - Original Vocal.wav | 303.952 | `b0e675a5ba157c48` |
| 12 | `december-table-chorus-phrasing` | December Table - Relaxed Chorus.wav | 303.952 | `9befb526425acc6f` |
| 13 | `december-table-new-session` | December Table - New Session.wav | 294.948 | `075444e5019391d1` |
| 14 | `december-table-original-band-vocal` | December Table - Original Band, New Chorus.wav | 303.952 | `063950f5d3c56306` |
| 15 | `december-table-full-retake` | December Table - Full Vocal Retake.wav | 303.952 | `6969cc1db256aa63` |
| 16 | `december-table-instrumental-only` | December Table - Instrumental Only.wav | 303.952 | `6e8e2c5107158da5` |
| 17 | `december-table-seven` | December Table - Seven Track Instrumental.wav | 303.952 | `e3e5856ff27da249` |
| 18 | `december-table-live` | December Table - Live Groove Instrumental.wav | 303.952 | `7f3a3e5d76df29e3` |
| 19 | `december-table-drum` | December Table - Studio Drums.wav | 303.952 | `b850a5dd6efd6f91` |
| 20 | `december-table-session` | December Table - Session Groove.wav | 303.952 | `4b1a45646e341e09` |
| 21 | `december-table-steady` | December Table - Straight Beat.wav | 303.952 | `aa25965eb95c63e3` |
| 22 | `december-table-pocket` | December Table - In Time.wav | 303.952 | `a130083e819257ee` |
| 23 | `december-table-night` | December Table - Afterglow.wav | 303.952 | `59f979e5c39c7b92` |
| 24 | `december-table-live-voice` | December Table - Live Groove.wav | 303.952 | `f81e577726f8c543` |

## 비교 결과를 읽는 법

각 번호에서 일곱 개의 24비트 스테레오 스템을 시간 0에서 시작해 같은 크기로 더했다. 모든 샘플을 부호 있는 정수로 읽고 24비트 단위로 맞춘 후 합산했다. 파일 해시 비교에는 WAV 헤더도 포함된다. 해시가 다르면 파일은 다르지만 어떤 연주 동작이 달라졌는지는 알 수 없다.

| 비교 | SHA-256이 동일한 스템 번호 | 확인한 범위 |
|---|---|---|
| 17 → 18 | 없음 | 일곱 파일 모두 달라졌다. |
| 18 → 19 | 02–07 | 드럼 이외의 여섯 파일이 유지됐다. |
| 19 → 20 | 없음 | 모든 파트의 파일이 바뀌었다. |
| 20 → 21 | 02–07 | 드럼만 변경됐다. |
| 21 → 22 | 07 | 직전 색소폰 파일을 유지했다. |
| 22 → 23 | 07 | 직전 색소폰 파일을 유지했다. |
| 18 → 24 | 반주 전체 | 24에 포함된 보컬 기여분을 빼면 18과 모든 샘플이 같다. |

17–23번은 각각 14,589,674프레임이다. 일곱 버전 각각에서 스템 합계와 마스터 사이의 최대 절대 오차는 0이다. 21–23의 색소폰이 같다는 사실을 18까지 소급하면 안 된다. 24에서는 사용자가 직접 고른 18의 색소폰을 사용한다.

## 로컬 재검증 예시

해당 WAV가 보관된 프로젝트 루트에서 Python, NumPy와 SoundFile을 사용한다. 입력은 읽기 전용으로 열고 10초씩 비교한다.

```python
from contextlib import ExitStack
from pathlib import Path
import numpy as np
import soundfile as sf

root = Path("outputs/exports")
band = root / "december-table-live/December Table - Live Groove Instrumental.wav"
folder = root / "december-table-live-voice"
mix = folder / "December Table - Live Groove.wav"
lead = folder / "Lead Vocal.wav"

def verify(master, sources):
    with ExitStack() as ctx:
        tracks = [ctx.enter_context(sf.SoundFile(p)) for p in [master, *sources]]
        assert all((f.frames, f.samplerate, f.channels, f.subtype) ==
                   (14589674, 48000, 2, "PCM_24") for f in tracks)
        for _ in range(0, tracks[0].frames, 480000):
            block = [f.read(480000, dtype="int32") >> 8 for f in tracks]
            assert np.array_equal(block[0], sum(block[1:]))

verify(mix, [band, lead])
for suffix in ["seven", "live", "drum", "session", "steady", "pocket", "night"]:
    directory = root / f"december-table-{suffix}"
    stems = sorted((directory / "Stems").glob("*.wav"))
    assert len(stems) == 7
    master, = directory.glob("December Table*.wav")
    verify(master, stems)
```

파일 해시와 오디오 데이터 해시는 서로 다르다. WAV와 ALAC 비교에서는 각각 FFmpeg로 같은 순서의 24비트 리틀엔디언 PCM으로 디코딩하고 컨테이너 메타데이터를 제외한 해시를 비교했다. MP3는 이 무손실 비교 대상에서 제외했다.

| 디코딩한 오디오 | WAV와 ALAC 공통 PCM SHA-256 |
|---|---|
| 18 반주 | `cce4c57e65b25477bb8175efce82f5d50abcc9b9aae1bab185b600ed33b05172` |
| 24 보컬 합주 | `4d1ec66589aacecf7be69b7a8960ff42b20dc5b1a9fe940f580dbb1c1840ecbd` |

<details>
<summary>대표 WAV 24개와 최종 보컬 스템의 전체 파일 SHA-256</summary>

```text
01  a6f8b336a65709c4f6ba08a3b8a7142bba45a8cd287a551c3b3cb5d01f73d817
02  79b1c15936f031ec6303a9896c010375a604d3e4ef154240b8ee46c700042e9f
03  23cef8038ce371984c3a0bd1cf375ea7ca34c836336632a998b8c853a7539dd7
04  11c34cf9d411f5c16358e61dee9485a0839f1af537c892a024c4bace05a25273
05  3ff09a1accc5fdccb2ecb6fd0c14ecac2916c5742f0dc332cfbda515dd4b7bfd
06  e05e4b86a996066a7047f6f7a7c0b01aa9a133e272c0e68e72ac228904087097
07  0ddd8c9d66122659179c1f5c0c317a22b90cf9d0f7181d83a0919a1edb1b330e
08  1d1b97f0b7dbd49fd9fbd637af918a9680abcfcee36a86fe8065743e1e74c9bc
09  7f20022b6beb21e6e87dc873030c2f2529895e151bf3a9177a0139b73512c209
10  c59cc8b969f1ad7acd67050d24388503f262a0667ace07efcde76bf001330b0b
11  b0e675a5ba157c48905b700c21a5949ae4e6f7695b435d7417d3bc6eba8c54ff
12  9befb526425acc6fb884008652a8300051d4b2298e44d002ced59686cdc77db8
13  075444e5019391d15dac70543db49bd71f63115977f7a8b559d8b2cb3741ee84
14  063950f5d3c5630611fc9fe2640eb3b10a60748fb92bb111560c37775c44711c
15  6969cc1db256aa63e909ad1c8418f4a038f188788008fc38e9c0df244670ffd1
16  6e8e2c5107158da594cb45c6577e3c06c3f59586e9f1c851ccd7267b5e9eb37a
17  e3e5856ff27da2496bbb25cc2df1ec93be98d3a52a7522c6bc48e6815e1f98ce
18  7f3a3e5d76df29e350e4cc56ad0b1c7c63e7b3b1cc1bfe9bedd8b36f7f2c2e8f
19  b850a5dd6efd6f9109d349c01df93d97114766eaaf1f57415e5002060a95e9dd
20  4b1a45646e341e09dc3b8d56a91a48e4332525672ae7442c94b8d77788731448
21  aa25965eb95c63e3488490066d316027f9f3b7d7e05660c00bc5ebb5f68d4e83
22  a130083e819257ee081d4da93431e8318e1e2231fd496ac9ca8e2ca957c53843
23  59f979e5c39c7b929cd056924ea7b86c62589abce081fbbb7d40b2622d08574a
24  f81e577726f8c543d8bd2a45f769f2fe9c6847f8dfbda9480a08aef0ff8c161c
24  34d5440eb16b6311946a04058250d7e5ab28c6fdef1617f8e6d12bfa498e5c69  Lead Vocal.wav
```

</details>
