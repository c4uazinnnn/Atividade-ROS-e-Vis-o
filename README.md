# ROS 2 e Visão Computacional

**Ponderada · ROS 2 e Visão Computacional · Módulo 6**  
**Autor:** Cauã Asquino (`caua.asquino@sou.inteli.edu.br`)

### **Video de explicação :** [Aqui](https://youtu.be/tL_i-XpOAac)

Pacote ROS 2 que lê uma imagem (`dog.png`), extrai contornos com **visão computacional implementada do zero** (NumPy) e reproduz o desenho no **turtlesim**.

---


## Visão geral

O projeto implementa a cadeia completa pedida na ponderada:

| Etapa | Onde está | Descrição |
|-------|-----------|-----------|
| Pré-processamento | `vision_pipeline.py` | Redimensionar, tons de cinza, filtro Gaussiano |
| Detecção de bordas | `vision_pipeline.py` | Sobel + Otsu + morfologia |
| Planejamento de caminho | `vision_pipeline.py` | Contornos ordenados → waypoints no espaço 11×11 |
| Controle ROS 2 | `turtle_draw_node.py` | Nó que move a tartaruga no `turtlesim` |
| Documentação | `README.md`, `docs/RELATORIO_TECNICO.md` | Instruções e justificativas |
| Demonstração | `atividade_ros_visao.ipynb` | Passo a passo + execução automática |

Fluxo de dados:

```
dog.png → [pipeline NumPy] → waypoints (x,y) → [nó ROS] → turtlesim
```


---

## Estrutura do repositório

```
.
├── README.md                      # Este guia
├── package.xml                    # Manifesto ROS 2
├── setup.py / setup.cfg           # Instalação do pacote Python
├── dog.png                        # Imagem padrão
├── atividade_ros_visao.ipynb      # Notebook principal
├── docs/
│   ├── RELATORIO_TECNICO.md       # Relatório da ponderada
│   └── CHECKLIST_ENTREGA.md       # Checklist antes de enviar
├── resource/
│   └── turtle_draw                # Marcador ament (arquivo vazio)
└── turtle_draw/
    ├── __init__.py
    ├── vision_pipeline.py         # Pipeline de visão
    └── turtle_draw_node.py        # Nó ROS
```

**Pastas geradas localmente:**

- `build/` — artefatos do `colcon build`
- `install/` — pacote instalado (`source install/setup.bash`)
- `log/` — logs de compilação
- `__pycache__/` — cache Python

---

## Requisitos de software

### Obrigatório para execução completa (com desenho no turtlesim)

| Componente | Versão / observação |
|------------|---------------------|
| **ROS 2** | Humble **ou** Jazzy |
| **turtlesim** | Pacote ROS (`ros-*-turtlesim`) |
| **colcon** | `python3-colcon-common-extensions` |
| **Python 3** | 3.10+ (compatível com o ROS instalado) |
| **NumPy** | Operações matriciais da pipeline |
| **OpenCV** | **Somente** `cv2.imread` para carregar imagem |
| **Matplotlib** | Visualizações no notebook |
| **Jupyter** | Notebook `atividade_ros_visao.ipynb` |

### Ambiente operacional

| SO | Notebook (células 1–5) | Desenho no turtlesim (célula 6) |
|----|------------------------|----------------------------------|
| **Ubuntu / Linux** | Sim | Sim (ROS local) |
| **Windows + WSL2** com ROS no WSL | Sim | Sim (notebook chama o WSL) |
| **Windows sem WSL** | Parcial | Não |
| **macOS sem ROS 2** | Parcial | Não |

---

## Instalação do ambiente

### Ubuntu 22.04 / WSL2 — ROS 2 Jazzy (exemplo)

```bash
sudo apt update
sudo apt install -y \
  ros-jazzy-desktop \
  ros-jazzy-turtlesim \
  python3-colcon-common-extensions \
  python3-pip \
  python3-opencv-python \
  python3-matplotlib \
  python3-numpy \
  jupyter-notebook

echo "source /opt/ros/jazzy/setup.bash" >> ~/.bashrc
source ~/.bashrc
```

### ROS 2 Humble

Substitua `jazzy` por `humble` nos nomes dos pacotes e em:

```bash
source /opt/ros/humble/setup.bash
```

### Verificar instalação

```bash
source /opt/ros/jazzy/setup.bash   # ou humble
ros2 pkg list | grep turtlesim
python3 -c "import numpy, cv2, matplotlib; print('OK')"
```

---

## Como clonar e preparar

```bash
git clone <URL_DO_SEU_REPOSITORIO>
cd "Atividade ROS e Visão"    # use o nome real da pasta após o clone
ls dog.png                    # deve existir na raiz
```

**Importante:**

- Execute o notebook e o `colcon` a partir da **raiz do projeto** (onde estão `dog.png` e `package.xml`).
- O repositório **não** inclui `install/`; ela é criada na compilação.
- No **Windows**, use **WSL2** com ROS instalado; a célula 6 do notebook invoca o WSL automaticamente.

**Distro WSL não padrão (opcional):**

```powershell
# PowerShell — antes de abrir o Jupyter
$env:WSL_DISTRO = "Ubuntu"
```

---

## Execução pelo notebook

Este é o fluxo principal de demonstração e correção.

### 1. Abrir o notebook

Na raiz do projeto:

```bash
cd "/caminho/para/Atividade ROS e Visão"
jupyter notebook atividade_ros_visao.ipynb
```

No Windows (com WSL), pode abrir o Jupyter no Windows; a célula ROS usa o WSL internamente.

### 2. Executar as células em ordem

| Célula | Conteúdo |
|--------|----------|
| **Preparação** | Imports (`vision_pipeline`, Matplotlib) |
| **1** | Carregar e exibir `dog.png` |
| **2** | Tons de cinza + suavização Gaussiana |
| **3** | Bordas Sobel + limpeza morfológica |
| **4** | Contornos extraídos sobre a imagem |
| **5** | Waypoints mapeados para o espaço 11×11 (pré-visualização) |
| **6** | **ROS 2 automático:** `colcon build` → `turtlesim` → desenho |

### 3. O que a célula 6 faz automaticamente

1. Detecta ROS 2 (`/opt/ros/jazzy` ou `humble`)
2. Valida se `turtlesim` está instalado
3. Executa `colcon build --packages-select turtle_draw`
4. Inicia `ros2 run turtlesim turtlesim_node` em segundo plano
5. Aguarda ~4 segundos
6. Executa `ros2 run turtle_draw no_desenho_da_tartaruga` com `dog.png`

**Parâmetros usados na célula 6:**

- `dimensao_maxima:=240`
- `passo_waypoint:=3`
- `velocidade:=4.0`

### 4. Resultado esperado

- Janela do **TurtleSim** abre no ambiente gráfico do WSL/Linux (requer WSLg ou X server no Windows).
- A tartaruga desenha o contorno do cachorro em traços pretos sobre o fundo azul.
- O terminal da célula mostra mensagens de compilação e código de saída `0` se tudo correu bem.

---

## Execução manual no terminal

Use quando quiser rodar sem o notebook ou depurar o pacote ROS isoladamente.

### Opção A — Repositório como workspace (raiz do clone)

```bash
cd "/caminho/para/Atividade ROS e Visão"
source /opt/ros/jazzy/setup.bash

colcon build --packages-select turtle_draw
source install/setup.bash
```

**Terminal 1 — simulador:**

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 run turtlesim turtlesim_node
```

**Terminal 2 — desenho:**

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 run turtle_draw no_desenho_da_tartaruga
```

### Opção B — Dentro de um workspace ROS clássico

```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src
git clone <URL> turtle_draw   # ou link simbólico para o projeto

cd ~/ros2_ws
source /opt/ros/jazzy/setup.bash
colcon build --packages-select turtle_draw
source install/setup.bash

# Terminais 1 e 2 como acima
```


### Windows (PowerShell + WSL)

```powershell
wsl bash -lc "cd '/mnt/c/caminho/para/Atividade ROS e Visão' && source /opt/ros/jazzy/setup.bash && colcon build --packages-select turtle_draw && source install/setup.bash && ros2 run turtlesim turtlesim_node"
```

(Abra outro terminal WSL para o nó de desenho.)

---

## Parâmetros do nó ROS

Nó: `no_desenho_da_tartaruga` · Pacote: `turtle_draw`

| Parâmetro | Padrão | Descrição |
|-----------|--------|-----------|
| `caminho_imagem` | `share/turtle_draw/dog.png` | Caminho da imagem de entrada |
| `dimensao_maxima` | `240` | Maior lado da imagem após redimensionamento |
| `velocidade` | `4.0` | Velocidade linear máxima (`cmd_vel`) |
| `tolerancia_waypoint` | `0.12` | Distância (unidades turtlesim) para considerar ponto alcançado |
| `passo_waypoint` | `3` | Amostragem: 1 = todos os pontos; 3 = um a cada três |
| `limiar_salto_contorno` | `1.25` | Se a distância entre waypoints consecutivos for maior, inicia novo segmento (caneta levantada) |

**Exemplo — desenho mais detalhado (mais lento):**

```bash
ros2 run turtle_draw no_desenho_da_tartaruga --ros-args \
  -p passo_waypoint:=1 \
  -p dimensao_maxima:=320
```

---

## Pipeline de visão (resumo técnico)

Implementação em `turtle_draw/vision_pipeline.py`. Detalhes e justificativas: [`docs/RELATORIO_TECNICO.md`](docs/RELATORIO_TECNICO.md).

| # | Etapa | Método |
|---|--------|--------|
| 1 | Carregamento | `cv2.imread` (único uso de OpenCV) |
| 2 | Redimensionamento | Interpolação por índices (`numpy.linspace`) — padrão até 320 px |
| 3 | Tons de cinza | BT.601: `0.299R + 0.587G + 0.114B` |
| 4 | Suavização | Convolução 2D + kernel Gaussiano 3×3 |
| 5 | Bordas | Sobel X/Y → magnitude → limiar Otsu × 1,2 |
| 6 | Morfologia | Dilatação/erosão para limpar ruído |
| 7 | Contornos | Componentes conectados, borda externa, ordenação 8-vizinhos |
| 8 | Mapeamento | Coluna → X, linha → Y invertido, escala para `[0, 11]` com margem 0,5 |

Funções principais para o notebook:

- `preprocessar_imagem`, `bordas_sobel`, `limpar_bordas`, `extrair_contornos`
- `construir_waypoints`, `construir_segmentos_waypoints`, `carregar_waypoints`

---

## Arquitetura ROS 2

```
┌─────────────────────┐     Pose      ┌──────────────────────┐
│  turtlesim_node     │──────────────▶│ no_desenho_da_tartaruga│
│  (simulador)        │◀──────────────│  (seu nó)              │
└─────────────────────┘   cmd_vel     └──────────┬───────────┘
         ▲                                        │
         │         SetPen / TeleportAbsolute      │
         └────────────────────────────────────────┘
                              │
                              ▼
                    vision_pipeline.py
                    (waypoints a partir da imagem)
```

**Tópicos e serviços usados:**

| Nome | Tipo |
|------|------|
| `/turtle1/pose` | `turtlesim/msg/Pose` (assinatura) |
| `/turtle1/cmd_vel` | `geometry_msgs/msg/Twist` (publicação) |
| `/turtle1/set_pen` | `turtlesim/srv/SetPen` |
| `/turtle1/teleport_absolute` | `turtlesim/srv/TeleportAbsolute` |

**Comportamento do desenho:**

1. Carrega waypoints via `carregar_waypoints()`
2. Segmenta por distância (`limiar_salto_contorno`)
3. Teleporta com caneta levantada ao início de cada segmento
4. Move com controle proporcional de orientação até cada waypoint

---

## Bibliotecas


| Usadas | Uso no projeto |
|-----------|----------------|
| **OpenCV** | Apenas `cv2.imread` em `carregar_imagem()` |
| **NumPy** | Toda a pipeline de processamento |
| **Matplotlib** | Visualização no notebook |
| **Proibido** para visão | Pillow, scikit-image, scipy (processamento), funções prontas de borda/contorno do OpenCV |

---


## Licença e contato

- **Licença:** Apache-2.0 (ver `package.xml`)
- **Autor:** Cauã Asquino — Inteli, Módulo 6

