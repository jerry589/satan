import * as collectorService from './collector.js'
import * as authService from './auth.js'
import * as analystService from './analyst.js'

// 目录扫描服务
export const directoryService = {
  scan: collectorService.scanDirectories
}

// 导出所有服务
export { collectorService }
export { authService }
export { analystService }
export default {
  collector: collectorService,
  directory: directoryService,
  auth: authService,
  analyst: analystService
}
