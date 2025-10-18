from setuptools import setup
import os
from glob import glob

package_name = 'localization_pkg'

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        # --- mandatory package index ---
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        # --- manifest ---
        ('share/' + package_name, ['package.xml']),
        # --- include entire subfolders dynamically ---
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'rviz'), glob('rviz/*.rviz')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Alec Brenes',
    maintainer_email='you@example.com',
    description='EKF-based localization node for RoboBoat simulation',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [],
    },
)
