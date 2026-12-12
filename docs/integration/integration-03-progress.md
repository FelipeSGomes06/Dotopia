# Integration 03 — progresso

Branch `feature/avatar-runtime-integration` (local, sem push). Base: `f18d581` (fim da Integration 02).

## Estágio atual
Preflight concluído (2026-12-12). Implementação em andamento.

## Fatos do preflight
- Eventos do Core (`EventLog`): `world.opened`, `world.closed`, `player.message`, `action.result`. Não existem eventos de
  voz, de aceitação de ação nem de fala (TTS).
- Voz: `VoiceInput` (`recording`, `busy`; worker de transcrição). TTS: `Speech.speak` enfileira num worker (PowerShell).
- Identidades: `Actions.Dot(id, name)`; `local` para a API local; a ponte Red manda o id da conta. Várias podem dividir
  um mundo. O V1 desenha 1 avatar.
- Olhar: extras dos nós `eyes_*_{left,right}_rt` de cada GLB de rosto: `gaze_table_gltf` (delta no espaço do bone
  `body`, p' = R·p + t, identidade no centro; yaw+ = +X = esquerda do personagem; pitch+ = para cima) e
  `gaze_corrective` (pesos com sinal, `morphs`, `morphs_closed`, `morphs_half`). Grade 7×5 (esfera/coelho) ou 9×7.
  Contrato: `avatar-engine/docs/specifications/gaze-interpolation-contract.md` (clamp, nlerp bilinear, c por malha).
  Limites por combinação: `contracts/face_fitting.v1.json` (o mod não usa limites do corpo).

## Feito (código, não commitado ainda no ponto desta nota)
- Core: `CompanionActivity` (sinais, fila limitada, inerte sem consumidor) + 1 linha de publicação em
  `DotopiaClient` (promote, closeSession, playerMessage, say, publishResult), `Actions.submit`, `VoiceInput`
  (begin, finally do job), `Speech.speak` (início/fim do worker).
- Avatar: `activity/ActivityTracker` + `ActivityState`; `model/GazeGrid`, `GazeTable`, `FaceGaze`;
  `asset/FaceGazeLoader`; `animation/GazeRig`, `Spring`, `CompanionBehavior`; `AvatarAnimator` em camadas;
  `AvatarFollower` reescrito (polar com molas, zona morta, desvio de blocos, visada); `AvatarClient` ligado;
  `AvatarSettings.companion_dot` (padrão `auto`).
- Fato verificado: a tabela de olhar vale no espaço do bone `body` passando pela translação de `eyes_gaze`
  (sapo: 0,58 mm do clipe `gaze` autoral contra 16,6 mm sem a translação).
- Testes: 67/67 (43 antigos + `ActivityTrackerTest` 11, `CompanionActivityTest` 6, `GazeRigTest` 7).
  Ajuste em teste antigo: `AvatarPoseTest` usa `CompanionBehavior.FLOAT_AMPLITUDE` com fator 0,7 (a flutuação
  agora soma duas senoides de períodos diferentes; a intenção — "flutua" — é a mesma).

## Próxima ação exata
Testes de `AvatarFollower` (obstáculo, túnel, teleporte) e `CompanionBehavior` (independência de fps, giro do corpo,
reações, acordar); depois commit local e validação no jogo.
