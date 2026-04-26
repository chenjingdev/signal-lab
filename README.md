# Signal Lab

컴퓨터가 원래 갖고 있는 주변 신호를 센서처럼 읽어보는 macOS 실험 대시보드입니다.  
Wi-Fi 전파 상태, 전력/thermal 변화, 현재 활성 앱, 마이크 입력, 간단한 라벨링을 한 화면에서 기록하고 비교합니다.

![Signal Lab dashboard](docs/assets/signal-lab-dashboard.png)

## What It Measures

Signal Lab은 별도 하드웨어 없이 macOS에서 얻을 수 있는 신호를 주기적으로 샘플링합니다.

| Signal | Source | Useful for |
| --- | --- | --- |
| Wi-Fi RSSI / Noise / SNR | macOS Wi-Fi telemetry | 자리 유무, 안테나 방향, 공유기 위치 변화 관찰 |
| Ping / Tx rate / MCS | Gateway ping + Wi-Fi link info | 네트워크 품질, 무선 링크 상태 변화 관찰 |
| Power / Voltage / Current | macOS power telemetry | 앱/작업 부하가 전력에 남기는 흔적 관찰 |
| Thermal state | `pmset` / system thermal info | 발열 상태와 성능 제한 징후 관찰 |
| Frontmost app | AppleScript / System Events | 전력 샘플과 실제 사용 앱을 자동 연결 |
| Mic bands | AVFoundation + PCM analysis | 주변 소리 레벨과 대역 변화 관찰 |

이 프로젝트의 목적은 “정확한 제품급 센서”가 아니라, 컴퓨터 주변에서 이미 새고 있는 신호를 얼마나 실험적으로 읽을 수 있는지 보는 것입니다.

## Quick Start

```bash
cd /Users/chenjing/dev/signal-lab
python3 -m pip install flask
./signal_lab.py web --port 8765 --sample-interval 1 --interval 1 --open
```

브라우저에서 직접 열려면:

```text
http://127.0.0.1:8765
```

## Common Commands

한 번만 현재 신호를 읽습니다.

```bash
./signal_lab.py status
```

라벨이 붙은 샘플을 CSV에 저장합니다.

```bash
./signal_lab.py collect --label present --seconds 60 --interval 1
./signal_lab.py collect --label away --seconds 60 --interval 1
```

수집한 라벨 데이터로 단순 baseline 모델을 만듭니다.

```bash
./signal_lab.py train
./signal_lab.py monitor --interval 1
```

## Data Files

| File | Contents |
| --- | --- |
| `signal_samples.csv` | Wi-Fi/link/ping 기반 샘플 |
| `power_activity_samples.csv` | 전력, thermal, 활성 앱 기반 샘플 |
| `signal_model.json` | `train` 명령으로 생성되는 간단한 baseline 모델 |

CSV는 그대로 남기 때문에 대시보드를 새로고침해도 누적 데이터를 다시 볼 수 있고, 나중에 pandas나 spreadsheet로 분석할 수 있습니다.

## Notes

- 현재 구현은 macOS용입니다.
- 일부 값은 Mac 모델, Wi-Fi 칩셋, OS 권한, 주변 공유기 위치에 따라 비어 있을 수 있습니다.
- 마이크와 톤 발생 기능은 실험용입니다. 불쾌감이 있으면 사용하지 않는 편이 낫습니다.
- 전력 데이터만으로 “무슨 앱을 쓰는지”를 안정적으로 맞히기는 어렵고, 앱별 부하의 거친 흔적을 보는 용도에 가깝습니다.

## Project Layout

```text
signal_lab.py              # CLI entry point
signal_lab/
  cli.py                   # command parser
  dashboard.py             # embedded dashboard HTML/CSS/JS
  telemetry.py             # Wi-Fi, power, audio, app telemetry
  web_app.py               # Flask API and sampler loops
  model.py                 # simple presence baseline model
  power_model.py           # power/activity summaries
  tone.py                  # optional tone generation helpers
docs/assets/
  signal-lab-dashboard.png # README screenshot
```
