import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as collectorApi from '@/services/collector'
import { ElMessage } from 'element-plus'

export const useOpsStore = defineStore('ops', () => {
  const ops = ref({})
  const createOp = (type, target) => {
    const id = Date.now().toString() + Math.random().toString(36).substr(2, 9)
    ops.value[id] = {
      id,
      type,
      target,
      status: 'pending',
      progress: 0,
      processed: 0,
      total: 0,
      result: null,
      error: null,
      startTime: Date.now(),
      taskId: null
    }
    return id
  }

  const getOp = (id) => ops.value[id]
  
  const opsByType = (type) => {
    return Object.values(ops.value)
      .filter(op => op.type === type)
      .sort((a, b) => b.startTime - a.startTime)
  }
  const startPolling = async (opId, pollFunc) => {
    const op = ops.value[opId]
    if (!op) return

    op.status = 'running'
    
    const poll = async () => {
      if (!ops.value[opId] || ['completed', 'failed', 'cancelled'].includes(ops.value[opId].status)) return

      try {
        const res = await pollFunc(op.target, op.taskId)
        const data = res.data || res
        
        if (ops.value[opId]) {
           const currentOp = ops.value[opId]
           let newStatus = data.status
           if (newStatus === 'done') newStatus = 'completed'
           else if (newStatus === 'error') newStatus = 'failed'
           else if (newStatus === 'canceled') newStatus = 'cancelled'
           
           currentOp.status = newStatus
           currentOp.progress = data.progress || 0
           currentOp.processed = data.processed || 0
           currentOp.total = data.total || 0
           
           if (data.result) currentOp.result = data.result
           if (data.error) currentOp.error = data.error
           if (data.message && !currentOp.error) currentOp.message = data.message

           if (['running', 'pending', 'started'].includes(currentOp.status)) {
             setTimeout(poll, 1000)
           }
        }
      } catch (err) {
        console.error('Polling error:', err)
        if (ops.value[opId]) {
           setTimeout(poll, 2000)
        }
      }
    }
    poll()
  }
  const startCmsDetection = async (target, { timeout = 30, mode = 'basic' } = {}) => {
    const opId = createOp('cmsDetection', target)
    const op = ops.value[opId]
    
    try {
      const res = await collectorApi.detectCmsAsync(target, { timeout })
      if (res.code === 0 || res.code === 200) {
        op.taskId = res.data.taskId
        startPolling(opId, collectorApi.pollCmsTask)
      } else {
        op.status = 'failed'
        op.error = res.message
        ElMessage.error(res.message)
      }
    } catch (err) {
      op.status = 'failed'
      op.error = err.message
      ElMessage.error(err.message)
    }
    return opId
  }
  const startWafDetection = async (target, { timeout = 60, mode = 'basic', bypass = 'none' } = {}) => {
    const opId = createOp('wafDetection', target)
    const op = ops.value[opId]
    
    try {
      const res = await collectorApi.detectWafAsync(target, { timeout, bypass })
      if (res.code === 0 || res.code === 200) {
        op.taskId = res.data.taskId
        startPolling(opId, collectorApi.pollWafTask)
      } else {
        op.status = 'failed'
        op.error = res.message
        ElMessage.error(res.message)
      }
    } catch (err) {
      op.status = 'failed'
      op.error = err.message
      ElMessage.error(err.message)
    }
    return opId
  }
  const startHostDiscovery = async (network, { timeout = 1000, max_workers = 100, mode = 'basic' } = {}) => {
    const opId = createOp('hostDiscovery', network)
    const op = ops.value[opId]

    try {
      const res = await collectorApi.discoverHostsAsync(network, { timeout, max_workers })
      if (res.code === 0 || res.code === 200) {
        op.taskId = res.data.taskId
        startPolling(opId, collectorApi.pollHostsTask)
      } else {
         op.status = 'failed'
         op.error = res.message
         ElMessage.error(res.message)
      }
    } catch (err) {
      op.status = 'failed'
      op.error = err.message
      ElMessage.error(err.message)
    }
    return opId
  }
  const startPortScan = async (target, { ports, timeout = 1000, max_workers = 100 } = {}) => {
    const opId = createOp('portScan', target)
    const op = ops.value[opId]

    try {
      const res = await collectorApi.scanPortsAsync(target, { ports, timeout, max_workers })
      if (res.code === 0 || res.code === 200) {
        op.taskId = res.data.taskId
        startPolling(opId, collectorApi.pollPortTask)
      } else {
        op.status = 'failed'
        op.error = res.message
        ElMessage.error(res.message)
      }
    } catch (err) {
      op.status = 'failed'
      op.error = err.message
      ElMessage.error(err.message)
    }
    return opId
  }
  const startDirectoryScan = async (target, { timeout = 30, threads = 10, tech_stack = '', mode = 'basic' } = {}) => {
    const opId = createOp('directoryScan', target)
    const op = ops.value[opId]

    try {
      const res = await collectorApi.scanDirectoriesAsync(target, { timeout, threads, tech_stack })
      if (res.code === 0 || res.code === 200) {
        op.taskId = res.data.taskId
        startPolling(opId, collectorApi.pollDirectoryTask)
      } else {
        op.status = 'failed'
        op.error = res.message
        ElMessage.error(res.message)
      }
    } catch (err) {
      op.status = 'failed'
      op.error = err.message
      ElMessage.error(err.message)
    }
    return opId
  }
  const cancelOp = async (id) => {
    const op = ops.value[id]
    if (!op) return
    
    try {
      if (op.taskId) {
        if (op.type === 'cmsDetection') await collectorApi.cancelCmsTask(op.target, op.taskId)
        else if (op.type === 'wafDetection') await collectorApi.cancelWafTask(op.target, op.taskId)
        else if (op.type === 'hostDiscovery') await collectorApi.cancelHostsTask(op.target, op.taskId)
        else if (op.type === 'portScan') await collectorApi.cancelPortTask(op.target, op.taskId)
        else if (op.type === 'directoryScan') await collectorApi.cancelDirectoryTask(op.target, op.taskId)
      }
      
      op.status = 'cancelled'
    } catch (err) {
      console.error('Cancel error:', err)
      ElMessage.error('取消失败: ' + err.message)
    }
  }

  return {
    ops,
    getOp,
    opsByType,
    startCmsDetection,
    startWafDetection,
    startHostDiscovery,
    startPortScan,
    startDirectoryScan,
    cancelOp
  }
})
