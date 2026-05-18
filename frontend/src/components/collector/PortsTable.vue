<template>
  <div>
    <el-table
      :data="ports"
      v-loading="loading"
      empty-text="暂无端口数据"
      style="width: 100%"
    >
      <el-table-column prop="port" label="端口" width="100" align="center" />
      <el-table-column
        prop="protocol"
        label="协议"
        width="120"
        align="center"
      />
      <el-table-column prop="service" label="服务" width="160" />
      <el-table-column prop="product" label="产品/中间件" />
      <el-table-column prop="version" label="版本" width="160" />
    </el-table>
  </div>
</template>

<script setup>
import { defineProps } from "vue";

defineProps({
  ports: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
});
</script>

<style scoped>
</style>


