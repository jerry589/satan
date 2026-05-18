// 导入页面组件
const Login = () => import('../views/auth/Login.vue')
const LayoutContainer = () => import('../components/LayoutContainer.vue')
const Dashboard = () => import('../views/Dashboard.vue')
const Profile = () => import('../views/Profile.vue')
const Vulnerabilities = () => import('../views/admin/Vulnerabilities.vue')
const Tasks = () => import('../views/Tasks.vue')
const AdminUsers = () => import('../views/admin/Users.vue')
const NotFound = () => import('../views/NotFound.vue')

// 管理员模块页面

// 收集员模块页面
const CollectorVulnStorage = () => import('../views/collector/VulnStorage.vue')
const CollectorTasks = () => import('../views/collector/Tasks.vue')
const CollectorTargetInfo = () => import('../views/collector/TargetInfo.vue')
const CollectorVulnAnalysis = () => import('../views/collector/VulnAnalysis.vue')

// 分析员模块页面
const AnalystTasks = () => import('../views/analyst/Tasks.vue')
const AnalystVulnStorage = () => import('../views/analyst/VulnStorage.vue')
const AnalystAnalytics = () => import('../views/analyst/Analytics.vue')

export const routes = [
    // 登录页面 - 独立布局
    {
        path: '/login',
        name: 'Login',
        component: Login,
        meta: {
            title: '登录',
            requiresAuth: false,
            hideForAuthenticated: true
        }
    },

    // 主应用布局 - 包含所有需要认证的页面
    {
        path: '/',
        component: LayoutContainer,
        meta: { requiresAuth: true },
        children: [
            {
                path: '',
                redirect: '/dashboard'
            },

            // 公共页面
            {
                path: 'dashboard',
                name: 'Dashboard',
                component: Dashboard,
                meta: { title: '系统首页', requiresAuth: true }
            },
            {
                path: 'profile',
                name: 'Profile',
                component: Profile,
                meta: { title: '个人中心', requiresAuth: true }
            },

            // 管理员模块路由
            {
                path: 'admin/vulnerabilities',
                name: 'AdminVulnerabilities',
                component: Vulnerabilities,
                meta: { title: '漏洞信息管理', module: 'admin', requiresAuth: true }
            },
            {
                path: 'admin/tasks',
                name: 'AdminTasks',
                component: Tasks,
                meta: { title: '任务信息管理', module: 'admin', requiresAuth: true }
            },
            {
                path: 'admin/users',
                name: 'AdminUsers',
                component: AdminUsers,
                meta: { title: '用户管理', module: 'admin', requiresAuth: true }
            },

            // 收集员模块路由
            {
                path: 'collector/vuln-storage',
                name: 'CollectorVulnStorage',
                component: CollectorVulnStorage,
                meta: { title: '漏洞存储管理', module: 'collector', requiresAuth: true }
            },
            {
                path: 'collector/tasks',
                name: 'CollectorTasks',
                component: CollectorTasks,
                meta: { title: '任务信息管理', module: 'collector', requiresAuth: true }
            },
            {
                path: 'collector/target-info',
                name: 'CollectorTargetInfo',
                component: CollectorTargetInfo,
                meta: { title: '目标信息收集', module: 'collector', requiresAuth: true }
            },
            {
                path: 'collector/host-discovery',
                name: 'CollectorHostDiscovery',
                component: () => import('../views/collector/HostDiscovery.vue'),
                meta: { title: '主机发现', module: 'collector', requiresAuth: true }
            },
            {
                path: 'collector/nslookup',
                name: 'CollectorNsLookup',
                component: () => import('../views/collector/NsLookup.vue'),
                meta: { title: 'NSLookup查询', module: 'collector', requiresAuth: true }
            },
            {
                path: 'collector/whois',
                name: 'CollectorWhois',
                component: () => import('../views/collector/WhoisQuery.vue'),
                meta: { title: 'Whois查询', module: 'collector', requiresAuth: true }
            },
            {
                path: 'collector/subdomains',
                name: 'CollectorSubdomains',
                component: () => import('../views/collector/SubdomainScan.vue'),
                meta: { title: '子域名枚举', module: 'collector', requiresAuth: true }
            },
            {
                path: 'collector/webshell',
                name: 'CollectorWebshell',
                component: () => import('../views/collector/WebshellGen.vue'),
                meta: { title: 'Webshell生成', module: 'collector', requiresAuth: true }
            },
            {
                path: 'collector/vuln-scan',
                name: 'CollectorVulnScan',
                component: () => import('../views/collector/VulnScan.vue'),
                meta: { title: '漏洞扫描(Nuclei)', module: 'collector', requiresAuth: true }
            },
            {
                path: 'collector/port-scan',
                name: 'CollectorPortScan',
                component: () => import('../views/collector/PortScan.vue'),
                meta: { title: '端口扫描', module: 'collector', requiresAuth: true }
            },
            {
                path: 'collector/api-discovery',
                name: 'CollectorApiDiscovery',
                component: () => import('../views/collector/ApiDiscovery.vue'),
                meta: { title: 'API安全探查', module: 'collector', requiresAuth: true }
            },
            {
                path: 'collector/waf-detection',
                name: 'CollectorWafDetection',
                component: () => import('../views/WafDetection.vue'),
                meta: { title: 'WAF识别', module: 'collector', requiresAuth: true }
            },
            {
                path: 'collector/cms-detection',
                name: 'CollectorCmsDetection',
                component: () => import('../views/CmsDetection.vue'),
                meta: { title: 'CMS识别', module: 'collector', requiresAuth: true }
            },
            {
                path: 'collector/directory-scan',
                name: 'CollectorDirectoryScan',
                component: () => import('../views/collector/DirectoryScan.vue'),
                meta: { title: '目录扫描', module: 'collector', requiresAuth: true }
            },
            {
                path: 'collector/vuln-analysis',
                name: 'CollectorVulnAnalysis',
                component: CollectorVulnAnalysis,
                meta: { title: '漏洞分析管理', module: 'collector', requiresAuth: true }
            },

            // 分析员模块路由
            {
                path: 'analyst/tasks',
                name: 'AnalystTasks',
                component: AnalystTasks,
                meta: { title: '任务信息管理', module: 'analyst', requiresAuth: true }
            },
            {
                path: 'analyst/vuln-storage',
                name: 'AnalystVulnStorage',
                component: AnalystVulnStorage,
                meta: { title: '漏洞存储管理', module: 'analyst', requiresAuth: true }
            },
            {
                path: 'analyst/analytics',
                name: 'AnalystAnalytics',
                component: AnalystAnalytics,
                meta: { title: '数据统计与分析', module: 'analyst', requiresAuth: true }
            }
        ]
    },

    // 404 页面 - 独立布局
    {
        path: '/404',
        name: 'NotFound',
        component: NotFound,
        meta: { title: '页面未找到', requiresAuth: false }
    },

    // 捕获所有未匹配的路由
    {
        path: '/:pathMatch(.*)*',
        redirect: '/404'
    }
]
