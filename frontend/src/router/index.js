import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user'
import { routes } from './routes'
import * as authService from '../services/auth.js'

const router = createRouter({
    history: createWebHistory(),
    routes
})

// 路由守卫
router.beforeEach(async (to, from, next) => {
    const userStore = useUserStore()
    if (!userStore.isAuthenticated && localStorage.getItem('token')) {
        userStore.initUserState()
        try {
            await authService.csrf()
            const res = await authService.me()
            if (res && res.code === 0 && res.data && res.data.user) {
                const { user } = res.data
                userStore.login(user, localStorage.getItem('token'))
            } else {
                userStore.logout()
            }
        } catch (e) {
            userStore.logout()
        }
    }

    // 设置页面标题
    if (to.meta.title) {
        document.title = `${to.meta.title} - 渗透测试辅助平台`
    }

    // 定义不需要认证的页面
    const publicPages = ['/login', '/404']
    const isPublicPage = publicPages.includes(to.path) || to.name === 'NotFound'

    // 如果是根路径，进行智能重定向
    if (to.path === '/') {
        if (userStore.isAuthenticated) {
            next('/dashboard')
        } else {
            next('/login')
        }
        return
    }

    // 如果是公开页面，直接放行
    if (isPublicPage) {
        // 但是如果已登录用户访问登录页，重定向到首页
        if (to.path === '/login' && userStore.isAuthenticated) {
            next('/dashboard')
            return
        }
        next()
        return
    }

    // 其他所有页面都需要认证
    if (!userStore.isAuthenticated) {
        next('/login')
        return
    }

    // 检查模块权限
    if (to.meta.module) {
        const role = userStore.userInfo.role
        // 如果是管理员，可以访问所有模块
        if (role === 'admin') {
            next()
            return
        }
        // 非管理员只能访问对应模块
        if (to.meta.module !== role) {
            next('/dashboard')
            return
        }
    }

    next()
})

export default router
