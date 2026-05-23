from __future__ import annotations

from pathlib import Path
from typing import List, Sequence, Tuple

import numpy as np

try:
    import cv2
except ImportError as exc:  # pragma: no cover - runtime dependency check
    cv2 = None
    _CV2_IMPORT_ERROR = exc
else:
    _CV2_IMPORT_ERROR = None

PontoPixel = Tuple[int, int]
WayPoint = Tuple[float, float]

DIMENSAO_MAXIMA_PADRAO = 320


def carregar_imagem(caminho_da_imagem: str | Path) -> np.ndarray:
    if cv2 is None:
        raise RuntimeError("O OpenCV é necessário apenas para carregar a imagem") from _CV2_IMPORT_ERROR

    imagem = cv2.imread(str(caminho_da_imagem), cv2.IMREAD_COLOR)
    if imagem is None:
        raise FileNotFoundError(f"Não foi possível carregar a imagem: {caminho_da_imagem}")
    return imagem


def redimensionar_imagem(imagem: np.ndarray, dimensao_maxima: int = DIMENSAO_MAXIMA_PADRAO) -> np.ndarray:
    altura, largura = imagem.shape[:2]
    maior_lado = max(altura, largura)
    if maior_lado <= dimensao_maxima:
        return imagem

    escala = dimensao_maxima / float(maior_lado)
    nova_altura = max(1, int(round(altura * escala)))
    nova_largura = max(1, int(round(largura * escala)))

    indices_y = np.linspace(0, altura - 1, nova_altura).round().astype(np.int32)
    indices_x = np.linspace(0, largura - 1, nova_largura).round().astype(np.int32)

    if imagem.ndim == 2:
        return imagem[np.ix_(indices_y, indices_x)]
    return imagem[indices_y][:, indices_x]


def converter_para_cinza(imagem: np.ndarray) -> np.ndarray:
    if imagem.ndim == 2:
        return imagem.astype(np.float32, copy=False)

    azul = imagem[:, :, 0].astype(np.float32)
    verde = imagem[:, :, 1].astype(np.float32)
    vermelho = imagem[:, :, 2].astype(np.float32)
    return 0.114 * azul + 0.587 * verde + 0.299 * vermelho


def correlacionar2d(imagem: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    imagem = imagem.astype(np.float32, copy=False)
    kernel = np.asarray(kernel, dtype=np.float32)
    kernel_height, kernel_width = kernel.shape
    pad_y = kernel_height // 2
    pad_x = kernel_width // 2
    padded = np.pad(imagem, ((pad_y, pad_y), (pad_x, pad_x)), mode='reflect')
    windows = np.lib.stride_tricks.as_strided(
        padded,
        shape=(imagem.shape[0], imagem.shape[1], kernel_height, kernel_width),
        strides=padded.strides[:2] + padded.strides[:2],
        writeable=False,
    )
    return np.tensordot(windows, kernel, axes=((2, 3), (0, 1))).astype(np.float32)


def filtro_gaussiano(imagem: np.ndarray) -> np.ndarray:
    kernel = np.array(
        [[1.0, 2.0, 1.0],
         [2.0, 4.0, 2.0],
         [1.0, 2.0, 1.0]],
        dtype=np.float32,
    ) / 16.0
    return correlacionar2d(imagem, kernel)


def normalizar_para_uint8(imagem: np.ndarray) -> np.ndarray:
    minimo = float(np.min(imagem))
    maximo = float(np.max(imagem))
    if maximo <= minimo:
        return np.zeros_like(imagem, dtype=np.uint8)

    escalado = (imagem - minimo) * (255.0 / (maximo - minimo))
    return np.clip(escalado, 0, 255).astype(np.uint8)


def limiar_otsu(imagem: np.ndarray) -> int:
    valores = normalizar_para_uint8(imagem).ravel()
    histograma = np.bincount(valores, minlength=256).astype(np.float64)
    total = valores.size
    soma_total = np.dot(np.arange(256, dtype=np.float64), histograma)

    soma_fundo = 0.0
    peso_fundo = 0.0
    melhor_limiar = 0
    melhor_variancia = -1.0

    for threshold in range(256):
        peso_fundo += histograma[threshold]
        if peso_fundo == 0:
            continue

        peso_frente = total - peso_fundo
        if peso_frente == 0:
            break

        soma_fundo += threshold * histograma[threshold]
        media_fundo = soma_fundo / peso_fundo
        media_frente = (soma_total - soma_fundo) / peso_frente
        variancia_entre_classes = peso_fundo * peso_frente * (media_fundo - media_frente) ** 2
        if variancia_entre_classes > melhor_variancia:
            melhor_variancia = variancia_entre_classes
            melhor_limiar = threshold

    return melhor_limiar


def bordas_sobel(imagem: np.ndarray) -> np.ndarray:
    sobel_x = np.array(
        [[-1.0, 0.0, 1.0],
         [-2.0, 0.0, 2.0],
         [-1.0, 0.0, 1.0]],
        dtype=np.float32,
    )
    sobel_y = np.array(
        [[-1.0, -2.0, -1.0],
         [0.0, 0.0, 0.0],
         [1.0, 2.0, 1.0]],
        dtype=np.float32,
    )
    grad_x = correlacionar2d(imagem, sobel_x)
    grad_y = correlacionar2d(imagem, sobel_y)
    magnitude = np.hypot(grad_x, grad_y)
    # Limiar mais alto reduz bordas fracas que viram ruído no desenho final.
    limiar = int(limiar_otsu(magnitude) * 1.2)
    return magnitude >= limiar


def dilatar_binario(mascara: np.ndarray, iteracoes: int = 1) -> np.ndarray:
    kernel = np.ones((3, 3), dtype=np.float32)
    resultado = mascara.astype(np.float32)
    for _ in range(iteracoes):
        resultado = correlacionar2d(resultado, kernel) > 0.0
    return resultado


def erodir_binario(mascara: np.ndarray, iteracoes: int = 1) -> np.ndarray:
    kernel = np.ones((3, 3), dtype=np.float32)
    resultado = mascara.astype(np.float32)
    for _ in range(iteracoes):
        resultado = correlacionar2d(resultado, kernel) >= 9.0
    return resultado


def limpar_bordas(mascara: np.ndarray) -> np.ndarray:
    limpa = dilatar_binario(mascara, iteracoes=1)
    limpa = erodir_binario(limpa, iteracoes=1)
    limpa = erodir_binario(limpa, iteracoes=1)
    limpa = dilatar_binario(limpa, iteracoes=1)
    return limpa


def componentes_conectados(mascara: np.ndarray) -> List[np.ndarray]:
    visitado = np.zeros_like(mascara, dtype=bool)
    componentes: List[np.ndarray] = []
    altura, largura = mascara.shape

    for inicio_y, inicio_x in np.argwhere(mascara):
        if visitado[inicio_y, inicio_x]:
            continue

        pilha = [(int(inicio_y), int(inicio_x))]
        visitado[inicio_y, inicio_x] = True
        pontos = []

        while pilha:
            y, x = pilha.pop()
            pontos.append((y, x))
            for delta_y in (-1, 0, 1):
                for delta_x in (-1, 0, 1):
                    if delta_y == 0 and delta_x == 0:
                        continue
                    vizinho_y = y + delta_y
                    vizinho_x = x + delta_x
                    if (
                        0 <= vizinho_y < altura
                        and 0 <= vizinho_x < largura
                        and mascara[vizinho_y, vizinho_x]
                        and not visitado[vizinho_y, vizinho_x]
                    ):
                        visitado[vizinho_y, vizinho_x] = True
                        pilha.append((vizinho_y, vizinho_x))

        componentes.append(np.asarray(pontos, dtype=np.int32))

    return componentes


def borda_do_componente(componente: np.ndarray, forma: Tuple[int, int]) -> np.ndarray:
    mascara = np.zeros(forma, dtype=bool)
    mascara[componente[:, 0], componente[:, 1]] = True

    contagem_vizinhos = np.zeros(forma, dtype=np.int16)
    contagem_vizinhos[1:, :] += mascara[:-1, :]
    contagem_vizinhos[:-1, :] += mascara[1:, :]
    contagem_vizinhos[:, 1:] += mascara[:, :-1]
    contagem_vizinhos[:, :-1] += mascara[:, 1:]

    borda = mascara & (contagem_vizinhos < 4)
    pontos = np.argwhere(borda)
    if pontos.size == 0:
        return componente
    return pontos.astype(np.int32)


def ordenar_pontos_do_componente(pontos: np.ndarray) -> List[PontoPixel]:
    pontos_ordenados = [tuple(ponto) for ponto in pontos.tolist()]
    if len(pontos_ordenados) <= 1:
        return pontos_ordenados

    conjunto_pontos = set(pontos_ordenados)
    atual = min(conjunto_pontos, key=lambda ponto: (ponto[0], ponto[1]))
    ordenados = [atual]
    visitados = {atual}
    deslocamentos_vizinhos = [
        (-1, -1), (-1, 0), (-1, 1),
        (0, 1),
        (1, 1), (1, 0), (1, -1),
        (0, -1),
    ]

    while len(visitados) < len(conjunto_pontos):
        proximo_ponto = None
        for delta_y, delta_x in deslocamentos_vizinhos:
            candidato = (atual[0] + delta_y, atual[1] + delta_x)
            if candidato in conjunto_pontos and candidato not in visitados:
                proximo_ponto = candidato
                break

        if proximo_ponto is None:
            restantes = np.array([ponto for ponto in conjunto_pontos if ponto not in visitados], dtype=np.int32)
            deslocamentos = restantes - np.array(atual, dtype=np.int32)
            distancias = np.sum(deslocamentos * deslocamentos, axis=1)
            proximo_ponto = tuple(restantes[int(np.argmin(distancias))])

        ordenados.append(proximo_ponto)
        visitados.add(proximo_ponto)
        atual = proximo_ponto

    return ordenados


def ordenar_contornos(contornos: List[List[PontoPixel]]) -> List[List[PontoPixel]]:
    if not contornos:
        return []

    restantes = list(range(len(contornos)))
    contornos_ordenados: List[List[PontoPixel]] = []
    ponto_atual = None

    while restantes:
        if ponto_atual is None:
            proximo_indice = min(restantes, key=lambda indice: (contornos[indice][0][0], contornos[indice][0][1]))
            inverter = False
        else:
            melhor_distancia = None
            proximo_indice = restantes[0]
            inverter = False
            for indice in restantes:
                ponto_inicio = contornos[indice][0]
                ponto_fim = contornos[indice][-1]
                distancia_inicio = (ponto_inicio[0] - ponto_atual[0]) ** 2 + (ponto_inicio[1] - ponto_atual[1]) ** 2
                distancia_fim = (ponto_fim[0] - ponto_atual[0]) ** 2 + (ponto_fim[1] - ponto_atual[1]) ** 2
                distancia_candidata = min(distancia_inicio, distancia_fim)
                inverter_candidato = distancia_fim < distancia_inicio
                if melhor_distancia is None or distancia_candidata < melhor_distancia:
                    melhor_distancia = distancia_candidata
                    proximo_indice = indice
                    inverter = inverter_candidato

        contorno = contornos[proximo_indice]
        if inverter:
            contorno = list(reversed(contorno))

        contornos_ordenados.append(contorno)
        ponto_atual = contorno[-1]
        restantes.remove(proximo_indice)

    return contornos_ordenados


def mapear_para_turtlesim(
    pontos: Sequence[PontoPixel],
    forma_da_imagem: Tuple[int, int],
    margem: float = 0.5,
) -> List[WayPoint]:
    if not pontos:
        return []

    altura, largura = forma_da_imagem[:2]
    maximo_x = 11.0 - margem
    maximo_y = 11.0 - margem
    escala_x = maximo_x - margem
    escala_y = maximo_y - margem
    denominador_largura = max(1, largura - 1)
    denominador_altura = max(1, altura - 1)

    waypoints: List[WayPoint] = []
    for linha, coluna in pontos:
        x = margem + (float(coluna) / float(denominador_largura)) * escala_x
        y = margem + ((float(denominador_altura - linha) / float(denominador_altura)) * escala_y)
        waypoints.append((float(np.clip(x, 0.0, 11.0)), float(np.clip(y, 0.0, 11.0))))
    return waypoints


def extrair_contornos(mascara: np.ndarray) -> List[List[PontoPixel]]:
    contornos: List[List[PontoPixel]] = []
    altura, largura = mascara.shape
    for componente in componentes_conectados(mascara):
        if componente.shape[0] < 40:
            continue

        minimo_y = int(np.min(componente[:, 0]))
        maximo_y = int(np.max(componente[:, 0]))
        minimo_x = int(np.min(componente[:, 1]))
        maximo_x = int(np.max(componente[:, 1]))
        altura_bbox = maximo_y - minimo_y + 1
        largura_bbox = maximo_x - minimo_x + 1

        # Remove linhas horizontais longas e finas (ex.: chão/fundo).
        if largura_bbox > int(0.9 * largura) and altura_bbox < int(0.08 * altura):
            continue

        borda = borda_do_componente(componente, mascara.shape)
        borda_ordenada = ordenar_pontos_do_componente(borda)
        if len(borda_ordenada) >= 8:
            contornos.append(borda_ordenada)
    return ordenar_contornos(contornos)


def preprocessar_imagem(imagem: np.ndarray, dimensao_maxima: int = DIMENSAO_MAXIMA_PADRAO) -> np.ndarray:
    imagem = redimensionar_imagem(imagem, dimensao_maxima=dimensao_maxima)
    cinza = converter_para_cinza(imagem)
    suavizada = filtro_gaussiano(cinza)
    return suavizada


def processar_contornos(caminho_da_imagem: str | Path, dimensao_maxima: int = DIMENSAO_MAXIMA_PADRAO) -> Tuple[np.ndarray, List[List[PontoPixel]]]:
    imagem = carregar_imagem(caminho_da_imagem)
    processada = preprocessar_imagem(imagem, dimensao_maxima=dimensao_maxima)
    bordas = limpar_bordas(bordas_sobel(processada))
    return processada, extrair_contornos(bordas)


def construir_segmentos_waypoints(
    caminho_da_imagem: str | Path,
    dimensao_maxima: int = DIMENSAO_MAXIMA_PADRAO,
) -> List[List[WayPoint]]:
    processada, contornos = processar_contornos(caminho_da_imagem, dimensao_maxima=dimensao_maxima)
    segmentos = [mapear_para_turtlesim(contorno, processada.shape) for contorno in contornos]
    return [segmento for segmento in segmentos if len(segmento) >= 2]


def construir_waypoints(caminho_da_imagem: str | Path, dimensao_maxima: int = DIMENSAO_MAXIMA_PADRAO) -> List[WayPoint]:
    imagem = carregar_imagem(caminho_da_imagem)
    processada = preprocessar_imagem(imagem, dimensao_maxima=dimensao_maxima)
    bordas = limpar_bordas(bordas_sobel(processada))
    contornos = extrair_contornos(bordas)

    pontos: List[PontoPixel] = []
    for contorno in contornos:
        pontos.extend(contorno)

    return mapear_para_turtlesim(pontos, processada.shape)


def carregar_waypoints(caminho_da_imagem: str | Path, dimensao_maxima: int = DIMENSAO_MAXIMA_PADRAO) -> List[WayPoint]:
    return construir_waypoints(caminho_da_imagem, dimensao_maxima=dimensao_maxima)


def carregar_segmentos_waypoints(
    caminho_da_imagem: str | Path,
    dimensao_maxima: int = DIMENSAO_MAXIMA_PADRAO,
) -> List[List[WayPoint]]:
    return construir_segmentos_waypoints(caminho_da_imagem, dimensao_maxima=dimensao_maxima)
