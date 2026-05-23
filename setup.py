from setuptools import find_packages, setup

package_name = 'turtle_draw'

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=('test',)),
    data_files=[
        ('share/ament_index/resource_index/packages', [f'resource/{package_name}']),
        (f'share/{package_name}', ['package.xml', 'README.md', 'dog.png']),
        (
            f'share/{package_name}/docs',
            ['docs/RELATORIO_TECNICO.md',],
        ),
    ],
    install_requires=['setuptools', 'numpy'],
    zip_safe=True,
    maintainer='Caua Asquino',
    maintainer_email='caua.asquino@sou.inteli.edu.br',
    description='Atividade em ROS 2 para pipeline de visão e desenho da tartaruga.',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'no_desenho_da_tartaruga = turtle_draw.turtle_draw_node:main',
        ],
    },
)
