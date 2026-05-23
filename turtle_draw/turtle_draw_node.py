from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import List, Sequence, Tuple

import rclpy
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import Twist
from rclpy.node import Node
from turtlesim.msg import Pose
from turtlesim.srv import SetPen, TeleportAbsolute

from turtle_draw.vision_pipeline import carregar_waypoints

WayPoint = Tuple[float, float]


def limitar(valor: float, minimo: float, maximo: float) -> float:
    return max(minimo, min(maximo, valor))


def normalizar_angulo(angulo: float) -> float:
    while angulo > math.pi:
        angulo -= 2.0 * math.pi
    while angulo < -math.pi:
        angulo += 2.0 * math.pi
    return angulo


class NoDesenhoDaTartaruga(Node):
    def __init__(self) -> None:
        super().__init__('no_desenho_da_tartaruga')

        imagem_padrao = str(Path(get_package_share_directory('turtle_draw')) / 'dog.png')
        self.declare_parameter('caminho_imagem', imagem_padrao)
        self.declare_parameter('dimensao_maxima', 240)
        self.declare_parameter('velocidade', 4.0)
        self.declare_parameter('tolerancia_waypoint', 0.12)
        self.declare_parameter('limiar_salto_contorno', 1.25)
        self.declare_parameter('passo_waypoint', 3)

        self.pose = None
        self.subscription_pose = self.create_subscription(Pose, '/turtle1/pose', self._retorno_pose, 10)
        self.publicador_velocidade = self.create_publisher(Twist, '/turtle1/cmd_vel', 10)
        self.cliente_caneta = self.create_client(SetPen, '/turtle1/set_pen')
        self.cliente_teleporte = self.create_client(TeleportAbsolute, '/turtle1/teleport_absolute')

    def _retorno_pose(self, mensagem: Pose) -> None:
        self.pose = mensagem

    def _aguardar_pose(self) -> None:
        while rclpy.ok() and self.pose is None:
            rclpy.spin_once(self, timeout_sec=0.1)

    def _aguardar_servico(self, cliente, nome_do_servico: str) -> None:
        while rclpy.ok() and not cliente.wait_for_service(timeout_sec=1.0):
            self.get_logger().info(f'Aguardando {nome_do_servico}...')

    def _chamar_servico(self, cliente, requisicao):
        future = cliente.call_async(requisicao)
        while rclpy.ok() and not future.done():
            rclpy.spin_once(self, timeout_sec=0.05)
        return future.result()

    def configurar_caneta(self, abaixada: bool) -> None:
        self._aguardar_servico(self.cliente_caneta, '/turtle1/set_pen')
        requisicao = SetPen.Request()
        requisicao.r = 20
        requisicao.g = 20
        requisicao.b = 20
        requisicao.width = 2
        requisicao.off = 0 if abaixada else 1
        self._chamar_servico(self.cliente_caneta, requisicao)

    def teletransportar(self, x: float, y: float, theta: float = 0.0) -> None:
        self._aguardar_servico(self.cliente_teleporte, '/turtle1/teleport_absolute')
        requisicao = TeleportAbsolute.Request()
        requisicao.x = float(x)
        requisicao.y = float(y)
        requisicao.theta = float(theta)
        self._chamar_servico(self.cliente_teleporte, requisicao)

    def parar(self) -> None:
        self.publicador_velocidade.publish(Twist())

    def mover_ate(self, alvo_x: float, alvo_y: float, velocidade: float, tolerancia: float) -> None:
        self._aguardar_pose()
        if self.pose is None:
            return

        while rclpy.ok():
            delta_x = alvo_x - self.pose.x
            delta_y = alvo_y - self.pose.y
            distancia = math.hypot(delta_x, delta_y)
            if distancia <= tolerancia:
                break

            orientacao_desejada = math.atan2(delta_y, delta_x)
            erro_orientacao = normalizar_angulo(orientacao_desejada - self.pose.theta)

            comando = Twist()
            comando.linear.x = limitar(distancia * 1.8, 0.0, velocidade)
            comando.angular.z = limitar(erro_orientacao * 6.0, -6.0, 6.0)
            if abs(erro_orientacao) > 0.6:
                comando.linear.x = 0.0

            self.publicador_velocidade.publish(comando)
            rclpy.spin_once(self, timeout_sec=0.02)

        self.parar()

    def segmentar_waypoints(self, waypoints: Sequence[WayPoint], limiar_salto: float) -> List[List[WayPoint]]:
        if not waypoints:
            return []

        segmentos: List[List[WayPoint]] = [[waypoints[0]]]
        for ponto_anterior, ponto_atual in zip(waypoints, waypoints[1:]):
            distancia = math.hypot(ponto_atual[0] - ponto_anterior[0], ponto_atual[1] - ponto_anterior[1])
            if distancia > limiar_salto:
                segmentos.append([ponto_atual])
            else:
                segmentos[-1].append(ponto_atual)
        return [segmento for segmento in segmentos if len(segmento) >= 2]

    def amostrar_segmento(self, segmento: Sequence[WayPoint], passo: int) -> List[WayPoint]:
        if not segmento:
            return []

        passo = max(1, int(passo))
        if passo == 1:
            return list(segmento)

        amostrados = list(segmento[::passo])
        if amostrados[-1] != segmento[-1]:
            amostrados.append(segmento[-1])
        return amostrados

    def desenhar_waypoints(self, waypoints: Sequence[WayPoint]) -> None:
        velocidade = float(self.get_parameter('velocidade').value)
        tolerancia = float(self.get_parameter('tolerancia_waypoint').value)
        limiar_salto = float(self.get_parameter('limiar_salto_contorno').value)
        passo_waypoint = int(self.get_parameter('passo_waypoint').value)
        segmentos = self.segmentar_waypoints(waypoints, limiar_salto=limiar_salto)
        segmentos = [self.amostrar_segmento(segmento, passo_waypoint) for segmento in segmentos]
        segmentos = [segmento for segmento in segmentos if len(segmento) >= 2]
        if not segmentos:
            self.get_logger().warning('Nenhum waypoint de contorno foi extraído da imagem.')
            return

        self._aguardar_pose()
        if self.pose is None:
            return

        self.configurar_caneta(False)
        primeiro_segmento = segmentos[0]
        self.teletransportar(primeiro_segmento[0][0], primeiro_segmento[0][1], 0.0)
        self.configurar_caneta(True)

        for indice_segmento, segmento in enumerate(segmentos):
            if indice_segmento > 0:
                self.configurar_caneta(False)
                self.teletransportar(segmento[0][0], segmento[0][1], 0.0)
                self.configurar_caneta(True)

            for ponto in segmento[1:]:
                self.mover_ate(ponto[0], ponto[1], velocidade=velocidade, tolerancia=tolerancia)

        self.configurar_caneta(False)
        self.parar()


def main(args=None) -> None:
    rclpy.init(args=args)
    node = NoDesenhoDaTartaruga()

    try:
        caminho_imagem = Path(str(node.get_parameter('caminho_imagem').value))
        dimensao_maxima = int(node.get_parameter('dimensao_maxima').value)
        waypoints = carregar_waypoints(caminho_imagem, dimensao_maxima=dimensao_maxima)
        node.desenhar_waypoints(waypoints)
        rclpy.spin_once(node, timeout_sec=0.1)
    finally:
        node.parar()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main(sys.argv)
