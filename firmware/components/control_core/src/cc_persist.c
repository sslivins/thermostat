#include "cc/cc_persist.h"

#include <string.h>

uint32_t cc_crc32(const void *data, size_t len) {
  const uint8_t *p = (const uint8_t *)data;
  uint32_t crc = 0xFFFFFFFFu;
  for (size_t i = 0; i < len; i++) {
    crc ^= p[i];
    for (int k = 0; k < 8; k++) crc = (crc >> 1) ^ (0xEDB88320u & (uint32_t)(-(int32_t)(crc & 1u)));
  }
  return ~crc;
}

typedef struct {
  cc_rec_hdr_t h;
  uint8_t payload[CC_REC_MAX_PAYLOAD];
} rec_buf_t;

static uint32_t rec_crc(const rec_buf_t *r) {
  rec_buf_t tmp;
  memcpy(&tmp, r, sizeof(tmp));
  tmp.h.crc = 0;
  return cc_crc32(&tmp, sizeof(cc_rec_hdr_t) + r->h.len);
}

/* 0 = valid, 1 = absent, 2 = corrupt */
static int read_copy(const cc_hal_t *hal, unsigned slot, rec_buf_t *r) {
  memset(r, 0, sizeof(*r));
  int n = hal->slot_read(hal->ctx, slot, r, sizeof(*r));
  if (n < 0) return 1;
  if ((size_t)n < sizeof(cc_rec_hdr_t)) return 2;
  if (r->h.magic != CC_REC_MAGIC || r->h.len > CC_REC_MAX_PAYLOAD) return 2;
  if ((size_t)n < sizeof(cc_rec_hdr_t) + r->h.len) return 2;
  if (rec_crc(r) != r->h.crc) return 2;
  return 0;
}

cc_pr_t cc_rec_read(const cc_hal_t *hal, cc_key_t key, uint16_t schema, void *payload, size_t len,
                    uint32_t *seq_out) {
  rec_buf_t a, b;
  int ra = read_copy(hal, (unsigned)key * 2u, &a);
  int rb = read_copy(hal, (unsigned)key * 2u + 1u, &b);
  const rec_buf_t *best = NULL;
  if (ra == 0 && rb == 0)
    best = (int32_t)(a.h.seq - b.h.seq) >= 0 ? &a : &b;
  else if (ra == 0)
    best = &a;
  else if (rb == 0)
    best = &b;
  if (!best) return (ra == 1 && rb == 1) ? CC_PR_ABSENT : CC_PR_CORRUPT;
  if (best->h.schema != schema || best->h.len != len) return CC_PR_SCHEMA;
  memcpy(payload, best->payload, len);
  if (seq_out) *seq_out = best->h.seq;
  return CC_PR_OK;
}

cc_pr_t cc_rec_write(const cc_hal_t *hal, cc_key_t key, uint16_t schema, const void *payload, size_t len) {
  if (len > CC_REC_MAX_PAYLOAD) return CC_PR_IO;
  rec_buf_t a, b;
  int ra = read_copy(hal, (unsigned)key * 2u, &a);
  int rb = read_copy(hal, (unsigned)key * 2u + 1u, &b);
  unsigned target;
  uint32_t seq;
  if (ra == 0 && rb == 0) {
    bool a_newer = (int32_t)(a.h.seq - b.h.seq) >= 0;
    target = a_newer ? 1u : 0u;
    seq = (a_newer ? a.h.seq : b.h.seq) + 1u;
  } else if (ra == 0) {
    target = 1u;
    seq = a.h.seq + 1u;
  } else if (rb == 0) {
    target = 0u;
    seq = b.h.seq + 1u;
  } else {
    target = 0u;
    seq = 1u;
  }
  rec_buf_t r;
  memset(&r, 0, sizeof(r));
  r.h.magic = CC_REC_MAGIC;
  r.h.schema = schema;
  r.h.len = (uint16_t)len;
  r.h.seq = seq;
  memcpy(r.payload, payload, len);
  r.h.crc = rec_crc(&r);
  const unsigned slot = (unsigned)key * 2u + target;
  if (hal->slot_write(hal->ctx, slot, &r, sizeof(cc_rec_hdr_t) + len) < 0) return CC_PR_IO;
  rec_buf_t back;
  if (read_copy(hal, slot, &back) != 0 || back.h.seq != seq || memcmp(back.payload, payload, len) != 0)
    return CC_PR_IO;
  return CC_PR_OK;
}

cc_pr_t cc_rec_erase(const cc_hal_t *hal, cc_key_t key) {
  int e1 = hal->slot_erase(hal->ctx, (unsigned)key * 2u);
  int e2 = hal->slot_erase(hal->ctx, (unsigned)key * 2u + 1u);
  if (e1 < 0 || e2 < 0) return CC_PR_IO;
  rec_buf_t r;
  if (read_copy(hal, (unsigned)key * 2u, &r) != 1 || read_copy(hal, (unsigned)key * 2u + 1u, &r) != 1)
    return CC_PR_IO;
  return CC_PR_OK;
}
