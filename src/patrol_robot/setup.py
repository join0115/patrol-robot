from glob import glob

from setuptools import find_packages, setup

package_name = 'patrol_robot'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='join0115',
    maintainer_email='join0115@users.noreply.github.com',
    description='Nav2 기반 자율 순찰 + FastAPI 웹 대시보드',
    license='MIT',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
    'console_scripts': [
        'patrol_node = patrol_robot.patrol_node:main',
        'dashboard_server = patrol_robot.dashboard_server:main',
    ],
},
)
