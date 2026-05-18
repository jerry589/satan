import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useUserStore = defineStore('user', () => {
  const isAuthenticated = ref(false)
  const token = ref('')
  const refreshToken = ref('')

  // 用户信息 - 初始为空，确保安全
  const userInfo = ref({
    id: null,
    username: '',
    email: '',
    role: '',
    avatar: ''
  })

  // 当前模块
  const currentModule = ref('admin')

  // 菜单配置
  const menuConfig = ref({
    admin: [
      { name: '系统首页', path: '/dashboard', icon: 'House' },
      { name: '个人中心', path: '/profile', icon: 'User' },
      { name: '用户管理', path: '/admin/users', icon: 'UserFilled' },
      { name: '漏洞信息管理', path: '/admin/vulnerabilities', icon: 'Warning' },
      { name: '任务信息管理', path: '/admin/tasks', icon: 'List' },
      // 收集员功能
      { name: '目标信息收集', path: '/collector/target-info', icon: 'Search' },
      { name: 'NSLookup', path: '/collector/nslookup', icon: 'Link' },
      { name: 'Whois查询', path: '/collector/whois', icon: 'Document' },
      { name: '子域名枚举', path: '/collector/subdomains', icon: 'Share' },
      { name: 'Webshell生成', path: '/collector/webshell', icon: 'Key' },
      { name: '漏洞扫描', path: '/collector/vuln-scan', icon: 'Aim' },
      { name: '主机发现', path: '/collector/host-discovery', icon: 'Connection' },
      { name: '端口扫描', path: '/collector/port-scan', icon: 'Monitor' },
      { name: 'API安全探查', path: '/collector/api-discovery', icon: 'Search' },
      { name: 'WAF识别', path: '/collector/waf-detection', icon: 'Lock' },
      { name: 'CMS识别', path: '/collector/cms-detection', icon: 'Platform' },
      { name: '目录扫描', path: '/collector/directory-scan', icon: 'Folder' },
      { name: '漏洞存储(收集)', path: '/collector/vuln-storage', icon: 'FolderOpened' },
      // 分析员功能
      { name: '数据统计与分析', path: '/analyst/analytics', icon: 'DataAnalysis' },
      { name: '漏洞存储(分析)', path: '/analyst/vuln-storage', icon: 'FolderOpened' }
    ],
    collector: [
      { name: '系统首页', path: '/dashboard', icon: 'House' },
      { name: '个人中心', path: '/profile', icon: 'User' },
      { name: '目标信息收集', path: '/collector/target-info', icon: 'Search' },
      { name: 'NSLookup', path: '/collector/nslookup', icon: 'Link' },
      { name: 'Whois查询', path: '/collector/whois', icon: 'Document' },
      { name: '子域名枚举', path: '/collector/subdomains', icon: 'Share' },
      { name: 'Webshell生成', path: '/collector/webshell', icon: 'Key' },
      { name: '漏洞扫描', path: '/collector/vuln-scan', icon: 'Aim' },
      { name: '主机发现', path: '/collector/host-discovery', icon: 'Connection' },
      { name: '端口扫描', path: '/collector/port-scan', icon: 'Monitor' },
      { name: 'API安全探查', path: '/collector/api-discovery', icon: 'Search' },
      { name: 'WAF识别', path: '/collector/waf-detection', icon: 'Lock' },
      { name: 'CMS识别', path: '/collector/cms-detection', icon: 'Platform' },
      { name: '目录扫描', path: '/collector/directory-scan', icon: 'Folder' },
      { name: '漏洞存储管理', path: '/collector/vuln-storage', icon: 'FolderOpened' },
      { name: '任务信息管理', path: '/collector/tasks', icon: 'List' }
    ],
    analyst: [
      { name: '系统首页', path: '/dashboard', icon: 'House' },
      { name: '个人中心', path: '/profile', icon: 'User' },
      { name: '数据统计与分析', path: '/analyst/analytics', icon: 'DataAnalysis' },
      { name: '任务信息管理', path: '/analyst/tasks', icon: 'List' },
      { name: '漏洞存储管理', path: '/analyst/vuln-storage', icon: 'FolderOpened' }
    ]
  })

  // 切换模块功能已移除 - 基于用户角色自动设置，提升安全性

  // 更新用户信息
  const updateUserInfo = (info) => {
    userInfo.value = { ...userInfo.value, ...info }
  }

  // 登录
  const login = (userData, authToken, authRefreshToken = '') => {
    userInfo.value = { ...userInfo.value, ...userData }
    token.value = authToken
    refreshToken.value = authRefreshToken
    isAuthenticated.value = true
    // 根据用户角色设置当前模块，确保权限一致性
    currentModule.value = userData.role || 'admin'
    localStorage.setItem('token', authToken)
    if (authRefreshToken) localStorage.setItem('refreshToken', authRefreshToken)
    localStorage.setItem('userInfo', JSON.stringify(userInfo.value))
  }

  // 登出
  const logout = () => {
    userInfo.value = {
      id: null,
      username: '',
      email: '',
      role: '',
      avatar: 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bcpng.png'
    }
    token.value = ''
    refreshToken.value = ''
    isAuthenticated.value = false
    currentModule.value = 'admin'
    localStorage.removeItem('token')
    localStorage.removeItem('refreshToken')
    localStorage.removeItem('userInfo')
  }
  const initUserState = () => {
    const savedUserInfo = localStorage.getItem('userInfo')
    const savedToken = localStorage.getItem('token')
    const savedRefreshToken = localStorage.getItem('refreshToken')

    if (savedToken && savedUserInfo) {
      try {
        const parsedUserInfo = JSON.parse(savedUserInfo)

        // 验证用户信息的完整性
        if (parsedUserInfo.username && parsedUserInfo.role) {
          userInfo.value = parsedUserInfo
          token.value = savedToken
          refreshToken.value = savedRefreshToken || ''
          isAuthenticated.value = true
          currentModule.value = parsedUserInfo.role || 'admin'
        } else {
          logout()
        }
      } catch (error) {
        console.error('解析用户信息失败:', error)
        logout()
      }
    } else {
      // 确保状态是干净的
      isAuthenticated.value = false
      token.value = ''
      refreshToken.value = ''
      userInfo.value = {
        id: null,
        username: '',
        email: '',
        role: '',
        avatar: ''
      }
    }
  }

  // 获取当前菜单
  const getCurrentMenu = computed(() => {
    return menuConfig.value[currentModule.value] || []
  })

  // 获取模块中文名
  const getModuleName = computed(() => {
    const moduleNames = {
      admin: '管理员模块',
      collector: '收集员模块',
      analyst: '分析员模块'
    }
    return moduleNames[currentModule.value] || '未知模块'
  })

  return {
    // 状态
    isAuthenticated,
    token,
    refreshToken,
    userInfo,
    currentModule,
    menuConfig,
    // 方法
    login,
    logout,
    initUserState,
    updateUserInfo,
    // 计算属性
    getCurrentMenu,
    getModuleName
  }
})
