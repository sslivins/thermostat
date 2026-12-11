/*
 * A/B records with schema, sequence and CRC32 (§5.5).
 * A write goes to the older (or bad) copy and is read back; a torn write
 * leaves the other copy intact.
 */
#ifndef CC_PERSIST_H
#define CC_PERSIST_H

#include "cc/cc_hal.h"

#ifdef __cplusplus
extern "C" {
#endif

#define CC_REC_MAX_PAYLOAD 240

typedef enum {
  CC_PR_OK = 0,
  CC_PR_ABSENT,  /* neither copy present (never written or erased) */
  CC_PR_CORRUPT, /* something present, no copy valid */
  CC_PR_SCHEMA,  /* a valid copy with another schema */
  CC_PR_IO       /* a copy unreadable, or a write/read-back/erase failed */
} cc_pr_t;

uint32_t cc_crc32(const void *data, size_t len);

/* Read the newest valid copy. *seq_out may be NULL. */
cc_pr_t cc_rec_read(const cc_hal_t *hal, cc_key_t key, uint16_t schema, void *payload, size_t len,
                    uint32_t *seq_out);
/* Write a new copy and verify it by read-back. */
cc_pr_t cc_rec_write(const cc_hal_t *hal, cc_key_t key, uint16_t schema, const void *payload, size_t len);
/* True if either copy is present but invalid (a torn or interrupted write). */
bool cc_rec_has_torn_copy(const cc_hal_t *hal, cc_key_t key);
/* Erase both copies and verify they read absent. */
cc_pr_t cc_rec_erase(const cc_hal_t *hal, cc_key_t key);

/* Header layout, exposed for corruption tests. */
typedef struct {
  uint32_t magic;
  uint16_t schema;
  uint16_t len;
  uint32_t seq;
  uint32_t crc;
} cc_rec_hdr_t;
#define CC_REC_MAGIC 0x31524343u /* "CCR1" */

#ifdef __cplusplus
}
#endif
#endif
