from setuptools import find_packages, setup

package_name = 'simuone_face_recognition'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='vivek',
    maintainer_email='vivek@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'face_status = simuone_face_recognition.face_status_node:main',
	    'face_detector = simuone_face_recognition.face_detector_node:main',
	    'guest_identity = simuone_face_recognition.guest_identity_node:main',
	    'bulk_enroll_employees = simuone_face_recognition.bulk_enroll_employees_node:main',
	    'employee_recognition = simuone_face_recognition.employee_recognition_node:main',
	    'greeting_manager = simuone_face_recognition.greeting_manager_node:main',
	    'guest_display = simuone_face_recognition.guest_display_node:main',
	    'guest_display_bridge = simuone_face_recognition.guest_display_bridge_node:main',
        ],
    },
)
