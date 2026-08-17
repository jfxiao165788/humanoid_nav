import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, GroupAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, SetRemap


def generate_launch_description():
    #=============================1.定位到包的地址=============================================================
    humanoid_nav2_dir = get_package_share_directory('humanoid_nav2')
    nav2_bringup_dir = get_package_share_directory('nav2_bringup')
    
    
    #=============================2.声明参数，获取配置文件路径===================================================
    # use_sim_time 这里要设置成true,因为gazebo是仿真环境，其时间是通过/clock话题获取，而不是系统时间
    # use_sim_time = LaunchConfiguration('use_sim_time', default='true') 
    map_yaml_path = LaunchConfiguration('map',default=os.path.join(humanoid_nav2_dir,'maps','speedbot-2f-v3.yaml'))
    nav2_param_path = LaunchConfiguration('params_file',default=os.path.join(humanoid_nav2_dir,'param','humanoid_nav2_stvl_teb_params.yaml'))
    rviz_config_dir = os.path.join(nav2_bringup_dir,'rviz','nav2_default_view.rviz')

    #=============================3.声明启动launch文件，传入：地图路径、是否使用仿真时间以及nav2参数文件==============
    # 使用navigation_launch.py而不是bringup_launch.py，因为我们使用fast-lio2进行定位，不需要AMCL
    # Remap all internal '/cmd_vel' publications from Nav2 stack to '/nav2_cmd_vel'
    nav2_bringup_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([nav2_bringup_dir,'/launch','/navigation_launch.py']),
        launch_arguments={
            'use_sim_time': 'false',
            'params_file': nav2_param_path
        }.items(),
    )

    nav2_bringup_group = GroupAction([
        # Apply a global remap for everything launched inside Nav2 bringup
        SetRemap(src='/cmd_vel', dst='/nav2_cmd_vel'),
        nav2_bringup_launch,
    ])
    
    # 单独启动map_server来加载地图
    map_server_node = Node(
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        output='screen',
        parameters=[{'use_sim_time': False,
                    'yaml_filename': map_yaml_path}]
    )
    
    # 为map_server添加lifecycle manager
    map_lifecycle_manager = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_map',
        output='screen',
        parameters=[{'use_sim_time': False,
                    'autostart': True,
                    'node_names': ['map_server']}]
    )
    rviz_node =  Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            arguments=['-d', rviz_config_dir],
            parameters=[
                # {'use_sim_time': use_sim_time}
                ],
            output='screen')
    
    return LaunchDescription([
        map_server_node,
        map_lifecycle_manager,
        nav2_bringup_group,
        rviz_node
    ])