<script setup lang="ts">
import { ref } from 'vue'
import { Copy, Check, Reply, Trash2, Pin, MoreHorizontal, ClipboardList } from 'lucide-vue-next'
import type { MessageOut } from '@/types/muse'

const props = defineProps<{ msg: MessageOut; isHuman: boolean }>()
const emit = defineEmits<{
  (e: 'quote', msg: MessageOut): void
  (e: 'pinMemory', msg: MessageOut): void
  (e: 'delete', msgId: number): void
  (e: 'createTask', msg: MessageOut): void
}>()

const copied = ref(false)
const open = ref(false)

async function copyFull() {
  await navigator.clipboard.writeText(props.msg.content).catch(() => {})
  copied.value = true
  window.setTimeout(() => (copied.value = false), 1500)
}
</script>

<template>
  <button
    type="button"
    aria-label="更多消息操作"
    class="lg:hidden h-10 w-10 -my-1 rounded-lg text-[#8A8A93] hover:bg-[#F1F1F3] hover:text-[#111113] text-[11px] inline-flex items-center justify-center gap-0.5 pressable"
    :aria-expanded="open"
    @click="open = !open"
  >
    <MoreHorizontal class="w-3.5 h-3.5" />
  </button>
  <div
    data-testid="message-actions"
    class="muse-action-bar items-center gap-0.5 px-1 py-0.5 rounded-full z-10 lg:opacity-60 lg:group-hover/msg:opacity-100 lg:focus-within:opacity-100 hover:opacity-100 transition-opacity"
    :class="open ? 'flex' : 'hidden lg:flex'"
  >
    <button type="button" title="复制全文" aria-label="复制全文" class="w-9 h-9 lg:w-6 lg:h-6 rounded-full pressable hover:bg-[#F1F1F3] hover:text-[#111113] flex items-center justify-center" @click="copyFull">
      <Check v-if="copied" class="w-3 h-3 text-[#10B981]" /><Copy v-else class="w-3 h-3" />
    </button>
    <button type="button" title="引用回复" aria-label="引用回复" class="w-9 h-9 lg:w-6 lg:h-6 rounded-full pressable hover:bg-[#F1F1F3] hover:text-[#111113] flex items-center justify-center" @click="emit('quote', msg)">
      <Reply class="w-3 h-3" />
    </button>
    <button type="button" title="一键钉选到频道长期记忆" aria-label="一键钉选到频道长期记忆" class="w-9 h-9 lg:w-6 lg:h-6 rounded-full pressable hover:bg-[#F1F1F3] hover:text-[#111113] flex items-center justify-center" @click="emit('pinMemory', msg)">
      <Pin class="w-3 h-3" />
    </button>
    <button type="button" title="转为任务" aria-label="转为任务" class="w-9 h-9 lg:w-6 lg:h-6 rounded-full pressable hover:bg-[#F1F1F3] hover:text-[#111113] flex items-center justify-center" @click="emit('createTask', msg)">
      <ClipboardList class="w-3 h-3" />
    </button>
    <button type="button" title="删除单条" aria-label="删除单条" class="w-9 h-9 lg:w-6 lg:h-6 rounded-full pressable hover:bg-[#FEF2F2] hover:text-[#DC2626] flex items-center justify-center" @click="emit('delete', msg.id)">
      <Trash2 class="w-3 h-3" />
    </button>
  </div>
</template>
