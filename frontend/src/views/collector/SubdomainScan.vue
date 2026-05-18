<template>
  <div class="subdomain-container">
    <el-card class="box-card">
      <template #header>
        <div class="card-header">
          <span>子域名枚举</span>
        </div>
      </template>
      
      <el-form :inline="true" :model="form" class="demo-form-inline">
        <el-form-item label="目标域名">
          <el-input v-model="form.target" placeholder="请输入域名 (e.g., example.com)" style="width: 300px" @keyup.enter="onScan"></el-input>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="onScan" :loading="loading">开始枚举</el-button>
        </el-form-item>
      </el-form>

      <div v-if="loading" class="loading-tip">
          <el-alert
            title="子域名枚举可能需要较长时间，请耐心等待..."
            type="info"
            :closable="false"
            show-icon
          />
      </div>

      <div v-if="result" class="result-area">
        <div class="result-header">
           <h3>{{ result.domain }} 的子域名 (共 {{ result.count }} 个)</h3>
        </div>
        
        <el-table :data="paginatedData" border stripe style="width: 100%" height="500">
           <el-table-column type="index" label="序号" width="80" />
           <el-table-column prop="subdomain" label="子域名">
              <template #default="{ row }">
                 <a :href="'http://' + row.subdomain" target="_blank" class="link">{{ row.subdomain }}</a>
              </template>
           </el-table-column>
        </el-table>

        <div class="pagination-container" v-if="result.subdomains && result.subdomains.length > 0">
           <el-pagination
             v-model:current-page="currentPage"
             v-model:page-size="pageSize"
             :page-sizes="[10, 20, 50, 100]"
             layout="total, sizes, prev, pager, next, jumper"
             :total="result.subdomains.length"
           />
        </div>
        
        <el-empty v-if="!result.subdomains || result.subdomains.length === 0" description="未发现子域名" />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { subdomainScan } from '@/services/collector'

const form = ref({
  target: ''
})
const loading = ref(false)
const result = ref(null)
const currentPage = ref(1)
const pageSize = ref(20)

const paginatedData = computed(() => {
    if (!result.value || !result.value.subdomains) return []
    const start = (currentPage.value - 1) * pageSize.value
    const end = start + pageSize.value
    return result.value.subdomains.slice(start, end).map(s => ({ subdomain: s }))
})

const onScan = async () => {
  if (!form.value.target) {
    ElMessage.warning('请输入域名')
    return
  }
  
  loading.value = true
  result.value = null
  currentPage.value = 1
  
  try {
    const res = await subdomainScan(form.value.target)
    if (res.code === 0 || res.code === 200) {
        result.value = res.data
        if (!result.value || !result.value.subdomains || result.value.subdomains.length === 0) {
             ElMessage.info('未发现子域名')
        } else {
             ElMessage.success(`扫描完成，发现 ${result.value.count} 个子域名`)
        }
    } else {
        ElMessage.error(res.message || '扫描失败')
    }
  } catch (error) {
    ElMessage.error('请求出错: ' + (error.message || '未知错误'))
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.subdomain-container {
  padding: 20px;
}
.result-area {
  margin-top: 20px;
}
.result-header {
  margin-bottom: 10px;
}
.loading-tip {
    margin-top: 20px;
}
.link {
    color: #409eff;
    text-decoration: none;
}
.link:hover {
    text-decoration: underline;
}
.pagination-container {
    margin-top: 20px;
    display: flex;
    justify-content: flex-end;
}
</style>
