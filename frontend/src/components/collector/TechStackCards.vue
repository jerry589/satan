<template>
  <div class="stack">
    <el-skeleton v-if="loading" animated :rows="4" />
    <template v-else>
      <div
        class="stack-group"
        v-for="(group, gIdx) in groups"
        :key="`group-${gIdx}-${group.title}`"
      >
        <div class="group-title">{{ group.title }}</div>
        <div class="tags">
          <el-tag
            v-for="(item, idx) in group.items"
            :key="`tag-${gIdx}-${idx}-${item.name}`"
            :type="item.type || 'info'"
            effect="light"
            size="small"
          >
            {{ item.name }}<span v-if="item.version"> {{ item.version }}</span>
          </el-tag>
          <el-empty
            v-if="!group.items || !group.items.length"
            description="暂无数据"
          />
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { defineProps } from "vue";

defineProps({
  groups: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
});
</script>

<style scoped>
.stack {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.stack-group .group-title {
  font-weight: 600;
  margin-bottom: 8px;
}
.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
</style>


