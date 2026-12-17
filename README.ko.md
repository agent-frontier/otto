# Otto

[English](README.md) · [프로젝트](https://agent-frontier.github.io/otto/) · [사용법](docs/usage.md)

다시 시작하더라도 효과가 있었던 방법까지 잊을 필요는 없습니다.
사용자가 목표를 정하면 Otto는 모델에 Bash와 편집할 수 있는 대화 기록을 제공합니다.
어떤 방법으로 문제를 풀고 어떤 맥락을 남길지는 모델이 선택합니다.

## Otto를 만드는 이유

두 매출 파일에 같은 주문이 들어 있다면 첫 번째 시도에서 중복으로 집계할 수 있습니다.
합계 검증을 통해 오류를 찾으면 이전 작업을 덮어쓰지 않고 다른 에이전트가 새 방법을 시도할 수 있게 하는 것이 목표입니다.
어떤 결과를 채택할지는 사용자가 정합니다.

| 상태 | 기능 |
|---|---|
| 사용 가능 | 터미널, 브라우저, 대화 편집, 사용량 표시, 체크포인트 |
| 실험 단계 | Python 3.11 이상에서 선택적 SDK를 사용하는 [GitHub Copilot](docs/copilot.md) |
| 계획 중 | Rust와 Tauri, 격리된 병렬 작업, 검증된 경험 공유 |

## 시작하기

Linux, macOS 또는 Windows의 WSL2에서 Git과 [uv](https://docs.astral.sh/uv/)를 사용하세요.

**현재 Otto는 샌드박스가 아닙니다.** 명령은 별도 확인 없이 사용자의 권한으로 실행됩니다.
신뢰할 수 없는 프로젝트는 일회용 환경에서 실행하세요.

```sh
git clone https://github.com/agent-frontier/otto.git
cd otto
uv sync --locked --python 3.12 --extra dev
uv run --no-sync otto --version
```

마지막 명령은 모델을 호출하지 않고 `otto`와 버전을 출력합니다. PyPI의 `otto`는 다른 프로젝트입니다.

[연결할 서비스](docs/usage.md#providers)를 선택하거나 [Copilot 안내](docs/copilot.md)를 따라 설정하세요.
터미널에서는 `uv run otto`, 브라우저에서는 `uv run otto web`으로 시작합니다.
데이터는 `~/.otto`에 저장하며 기존 계정이나 세션을 가져오지 않습니다.

## 더 알아보기

[설정](docs/config.md) · [안전](docs/security.md) · [작업 공간](docs/workbench.md) ·
[데스크톱](desktop/README.md) (Node 22.12+)

Otto는 [Microsoft FreeHand](https://github.com/microsoft/FreeHand)에서 파생되어 독립적으로 관리됩니다.
[MIT 라이선스](LICENSE) · [타사 고지](THIRD_PARTY_NOTICES.md)
