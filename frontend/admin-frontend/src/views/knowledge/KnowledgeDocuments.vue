<script setup>
import EmptyPanel from "../../components/common/EmptyPanel.vue";
import { useKnowledge } from "../../stores/knowledge";

const { knowledgeChunks } = useKnowledge();
</script>

<template>
  <div class="panel documents">
    <div class="panel-title">
      <h2>已入库知识切片</h2>
      <span>{{ knowledgeChunks.length }}</span>
    </div>
    <div class="document-scroll">
      <table v-if="knowledgeChunks.length">
        <thead>
          <tr>
            <th>来源文件 / ID</th>
            <th>切片内容</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="chunk in knowledgeChunks" :key="chunk.id">
            <td>
              <strong>{{ chunk.file_name }}</strong
              ><small>{{ chunk.id }}</small>
            </td>
            <td>{{ chunk.content }}</td>
          </tr>
        </tbody>
      </table>
      <EmptyPanel
        v-else
        large
        title="暂无知识切片"
        description="请在左侧上传平台规则 PDF 文档"
      />
    </div>
  </div>
</template>
