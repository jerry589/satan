<template>
  <div class="whois-container">
    <el-card class="box-card">
      <template #header>
        <div class="card-header">
          <span>Whois 查询</span>
        </div>
      </template>
      
      <el-form :inline="true" :model="form" class="demo-form-inline">
        <el-form-item label="目标域名">
          <el-input v-model="form.target" placeholder="请输入域名 (e.g., example.com)" style="width: 300px" @keyup.enter="onQuery"></el-input>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="onQuery" :loading="loading">查询</el-button>
        </el-form-item>
      </el-form>

      <div v-if="result" class="result-area">
        <div class="result-header">
           <h3>{{ result.domain_name || form.target }} 的Whois信息</h3>
        </div>
        
        <el-descriptions border :column="1">
          <el-descriptions-item label="注册商 (Registrar)">{{ formatValue(result.registrar) }}</el-descriptions-item>
          <el-descriptions-item label="Whois 服务器">{{ formatValue(result.whois_server) }}</el-descriptions-item>
          <el-descriptions-item label="创建日期">{{ formatValue(result.creation_date) }}</el-descriptions-item>
          <el-descriptions-item label="更新日期">{{ formatValue(result.updated_date) }}</el-descriptions-item>
          <el-descriptions-item label="过期日期">{{ formatValue(result.expiration_date) }}</el-descriptions-item>
          <el-descriptions-item label="域名服务器 (Name Servers)">
            <div v-if="Array.isArray(result.name_servers)">
              <div v-for="(ns, index) in result.name_servers" :key="index">{{ ns }}</div>
            </div>
            <span v-else>{{ result.name_servers }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="状态 (Status)">
             <div v-if="Array.isArray(result.status)">
              <div v-for="(s, index) in result.status" :key="index">{{ s }}</div>
            </div>
            <span v-else>{{ result.status }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="电子邮件">{{ formatValue(result.emails) }}</el-descriptions-item>
          <el-descriptions-item label="注册人信息">
             <div v-if="result.org">组织: {{ result.org }}</div>
             <div v-if="result.name">姓名: {{ result.name }}</div>
             <div v-if="result.country">国家: {{ result.country }}</div>
             <div v-if="result.city">城市: {{ result.city }}</div>
          </el-descriptions-item>
        </el-descriptions>

        <el-collapse v-if="result.raw_text" style="margin-top: 20px;">
          <el-collapse-item title="原始Whois信息" name="1">
            <pre class="raw-text">{{ result.raw_text }}</pre>
          </el-collapse-item>
        </el-collapse>
        
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { whoisQuery } from '@/services/collector'

const form = ref({
  target: ''
})
const loading = ref(false)
const result = ref(null)

const formatValue = (val) => {
    if (!val) return '未知'
    if (Array.isArray(val)) return val.join(', ')
    return val
}

const onQuery = async () => {
  if (!form.value.target) {
    ElMessage.warning('请输入域名')
    return
  }
  
  loading.value = true
  result.value = null
  
  try {
    const res = await whoisQuery(form.value.target)
    if (res.code === 0 || res.code === 200) {
        result.value = res.data
        if (!result.value || Object.keys(result.value).length === 0) {
             ElMessage.info('未查询到Whois信息')
        } else {
             ElMessage.success('查询成功')
        }
    } else {
        ElMessage.error(res.message || '查询失败')
    }
  } catch (error) {
    ElMessage.error('请求出错: ' + (error.message || '未知错误'))
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.whois-container {
  padding: 20px;
}
.result-area {
  margin-top: 20px;
}
.result-header {
  margin-bottom: 10px;
}
.raw-text {
  background-color: #f5f7fa;
  padding: 10px;
  border-radius: 4px;
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 400px;
  overflow-y: auto;
  font-family: monospace;
}
</style>
