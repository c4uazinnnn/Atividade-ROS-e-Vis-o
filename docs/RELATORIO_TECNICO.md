# Relatório Técnico — Turtle Draw

**Autor:** Cauã Asquino (`caua.asquino@sou.inteli.edu.br`)  
**Disciplina:**  Ponderada Atividade ROS e Visão     
**Pacote ROS 2:** `turtle_draw`  
**Data:** 2026

---

## 1. Objetivo

Implementar uma pipeline de visão computacional **sem bibliotecas prontas de processamento de imagem** (apenas NumPy; OpenCV restrito ao `imread`) e um **pacote ROS 2 em Python** que controle a tartaruga do `turtlesim` para desenhar os contornos extraídos de uma imagem (`dog.png`), demonstrando a cadeia **percepção → planejamento de caminho → controle**.

---

## 2. Pré-processamento

**Redimensionamento:** se o maior lado da imagem excede `dimensao_maxima`, a imagem é reduzida por reamostragem com índices (`numpy.linspace`), preservando a proporção. No notebook usa-se até **320 px**; no nó ROS o padrão é **240 px** para reduzir tempo de desenho no espaço 11×11 do `turtlesim`.

**Justificativa:** imagens em alta resolução geram milhares de waypoints e tornam o desenho lento; o redimensionamento mantém a forma global do objeto.

**Tons de cinza:** conversão com pesos ITU-R BT.601 (`0.299R + 0.587G + 0.114B`), adequada a cenas naturais e alinhada à percepção de luminância.

**Filtro Gaussiano 3×3:** convolução 2D implementada manualmente (`numpy.lib.stride_tricks` + padding espelhado). Reduz ruído de alta frequência antes do gradiente, evitando falsas bordas.

---

## 3. Detecção de bordas

**Operador de Sobel:** kernels 3×3 em X e Y; magnitude. Escolhido por equilíbrio entre simplicidade, custo computacional e qualidade em objetos com contraste moderado (animal vs. fundo).

**Limiar de Otsu:** calculado sobre a magnitude normalizada para 8 bits; multiplicado por **1,2** para um limiar mais restritivo e menos fragmentação no desenho.

**Morfologia binária:** sequência dilatação → erosão → erosão → dilatação (abertura + fechamento com kernel 3×3), conectando segmentos de borda próximos e removendo pixels isolados.

---

## 4. Planejamento de caminho

**Componentes conectados:** varredura com pilha em 8-vizinhos sobre a máscara binária de bordas.

**Filtros heurísticos:** remoção de componentes com menos de 40 pixels e de faixas horizontais largas e baixas (ex.: chão em `dog.png`).

**Borda do componente:** pixels com menos de quatro vizinhos 4-conectados na máscara — aproximação da curva externa do blob.

**Ordenação dos pontos:** percurso em cadeia por vizinhos 8-direções; em becos sem vizinho, salto ao ponto não visitado mais próximo. Vários contornos são ordenados entre si pelo extremo geograficamente mais próximo.

**Mapeamento para o turtlesim:** coluna da imagem → eixo X, linha → eixo Y **invertido** (origem da imagem no canto superior esquerdo), normalização linear para o intervalo **[0, 11]** com margem **0,5**. Todos os contornos são concatenados em uma lista de waypoints; o nó ROS segmenta por distância antes de desenhar.

---

## 5. Controle ROS 2

**Nó:** `no_desenho_da_tartaruga` (`turtle_draw_node.py`).

**Fluxo:**

1. `carregar_waypoints(caminho_imagem)` executa a pipeline;
2. `segmentar_waypoints` divide a lista quando o salto entre pontos consecutivos excede `limiar_salto_contorno` (padrão 1,25);
3. Para cada segmento: teleporte com caneta levantada (`set_pen`), caneta abaixada, navegação com `cmd_vel` (controle proporcional de orientação);
4. Amostragem `passo_waypoint=3` para equilibrar fidelidade e tempo.

**Interfaces:** assina `/turtle1/pose`; publica em `/turtle1/cmd_vel`; usa serviços `/turtle1/set_pen` e `/turtle1/teleport_absolute`.

---

## 6. Dificuldades encontradas

| Problema | Mitigação |
|----------|-----------|
| Ruído e linha de chão na imagem | Filtro de bounding box + Otsu mais restritivo |
| Bordas descontínuas | Morfologia e ordenação por proximidade |
| Tempo de desenho longo | `dimensao_maxima=240`, `passo_waypoint=3` |
| Workspace sem `install/` após clone | Notebook executa `colcon build` na célula ROS |
| Windows + ROS | Execução via WSL2 a partir do notebook |
| Traços entre contornos distantes | Segmentação por `limiar_salto_contorno` + teleporte com caneta levantada |

---

## 7. Conclusão

O projeto atende aos requisitos da ponderada: pipeline de visão implementada manualmente com NumPy, pacote ROS 2 funcional integrado ao `turtlesim`, notebook com validação visual de cada etapa e documentação das escolhas técnicas. A separação entre `vision_pipeline.py` (percepção e planejamento) e `turtle_draw_node.py` (controle) facilita manutenção, testes e a gravação do vídeo demonstrativo.

**Como reproduzir:** ver `README.md` — execução recomendada pelo `atividade_ros_visao.ipynb` (célula 6 compila o pacote e inicia o desenho automaticamente).
