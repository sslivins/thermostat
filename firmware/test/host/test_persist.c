/* A/B records (§5.5): torn writes, CRC, sequence wrap, schema, I/O failure. */
#include <string.h>

#include "sim.h"
#include "unity.h"

static sim_t S;
void setUp(void) {
  memset(&S, 0, sizeof(S));
  sim_hal_init(&S);
}
void tearDown(void) {}

typedef struct {
  uint32_t a;
  uint8_t b[20];
} pay_t;

static void test_roundtrip_and_alternation(void) {
  pay_t p = {7, {1, 2, 3}}, q;
  uint32_t seq;
  TEST_ASSERT_EQUAL(CC_PR_ABSENT, cc_rec_read(&S.hal, CC_KEY_GATE, 1, &q, sizeof(q), NULL));
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_GATE, 1, &p, sizeof(p)));
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_GATE, 1, &q, sizeof(q), &seq));
  TEST_ASSERT_EQUAL_MEMORY(&p, &q, sizeof(p));
  TEST_ASSERT_EQUAL_UINT32(1, seq);
  /* the next write goes to the other copy */
  p.a = 8;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_GATE, 1, &p, sizeof(p)));
  TEST_ASSERT_TRUE(S.hw.slot_len[CC_KEY_GATE * 2] > 0 && S.hw.slot_len[CC_KEY_GATE * 2 + 1] > 0);
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_GATE, 1, &q, sizeof(q), &seq));
  TEST_ASSERT_EQUAL_UINT32(8, q.a);
  TEST_ASSERT_EQUAL_UINT32(2, seq);
}

/* A torn write (any byte truncation or flip of the newer copy) falls back to the older copy. */
static void test_torn_write_every_offset(void) {
  pay_t p = {1, {0}}, q;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_GATE, 1, &p, sizeof(p)));
  p.a = 2;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_GATE, 1, &p, sizeof(p)));
  const unsigned newer = CC_KEY_GATE * 2 + 1;
  uint8_t saved[256];
  const int len = S.hw.slot_len[newer];
  memcpy(saved, S.hw.slot[newer], sizeof(saved));
  for (int cut = 0; cut < len; cut++) {
    S.hw.slot_len[newer] = cut;
    TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_GATE, 1, &q, sizeof(q), NULL));
    TEST_ASSERT_EQUAL_UINT32(1, q.a);
  }
  S.hw.slot_len[newer] = len;
  for (int i = 0; i < len; i++) {
    memcpy(S.hw.slot[newer], saved, sizeof(saved));
    S.hw.slot[newer][i] ^= 0x10;
    TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_GATE, 1, &q, sizeof(q), NULL));
    TEST_ASSERT_EQUAL_UINT32(1, q.a);
  }
}

static void test_both_corrupt_and_schema(void) {
  pay_t p = {1, {0}}, q;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_GATE, 1, &p, sizeof(p)));
  S.hw.slot[CC_KEY_GATE * 2][5] ^= 1;
  TEST_ASSERT_EQUAL(CC_PR_CORRUPT, cc_rec_read(&S.hal, CC_KEY_GATE, 1, &q, sizeof(q), NULL));
  setUp();
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_GATE, 1, &p, sizeof(p)));
  TEST_ASSERT_EQUAL(CC_PR_SCHEMA, cc_rec_read(&S.hal, CC_KEY_GATE, 2, &q, sizeof(q), NULL));
  TEST_ASSERT_EQUAL(CC_PR_SCHEMA, cc_rec_read(&S.hal, CC_KEY_GATE, 1, &q, sizeof(q) - 1, NULL));
}

static void test_write_failure_and_erase(void) {
  pay_t p = {1, {0}}, q;
  S.hw.fail_writes = 1;
  TEST_ASSERT_EQUAL(CC_PR_IO, cc_rec_write(&S.hal, CC_KEY_PROOF_RESV, 1, &p, sizeof(p)));
  TEST_ASSERT_EQUAL(CC_PR_ABSENT, cc_rec_read(&S.hal, CC_KEY_PROOF_RESV, 1, &q, sizeof(q), NULL));
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_PROOF_RESV, 1, &p, sizeof(p)));
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_PROOF_RESV, 1, &p, sizeof(p)));
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_erase(&S.hal, CC_KEY_PROOF_RESV));
  TEST_ASSERT_EQUAL(CC_PR_ABSENT, cc_rec_read(&S.hal, CC_KEY_PROOF_RESV, 1, &q, sizeof(q), NULL));
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_PROOF_RESV, 1, &p, sizeof(p)));
  S.hw.fail_erases = 1;
  TEST_ASSERT_EQUAL(CC_PR_IO, cc_rec_erase(&S.hal, CC_KEY_PROOF_RESV));
}

/* Sequence comparison survives the 32-bit wrap. */
static void test_seq_wrap(void) {
  pay_t p = {1, {0}}, q;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_GATE, 1, &p, sizeof(p)));
  cc_rec_hdr_t *h = (cc_rec_hdr_t *)S.hw.slot[CC_KEY_GATE * 2];
  /* rewrite copy A with seq 0xFFFFFFFF and a fixed CRC */
  h->seq = 0xFFFFFFFFu;
  h->crc = 0;
  uint8_t tmp[256];
  memcpy(tmp, S.hw.slot[CC_KEY_GATE * 2], sizeof(tmp));
  h->crc = cc_crc32(tmp, sizeof(cc_rec_hdr_t) + sizeof(p));
  p.a = 2;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_GATE, 1, &p, sizeof(p)));
  uint32_t seq;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_GATE, 1, &q, sizeof(q), &seq));
  TEST_ASSERT_EQUAL_UINT32(2, q.a);
  TEST_ASSERT_EQUAL_UINT32(0, seq);
}

static void test_crc32_vector(void) {
  TEST_ASSERT_EQUAL_HEX32(0xCBF43926u, cc_crc32("123456789", 9));
}

/* Finding 4: an unreadable copy is an I/O error, never absence. */
static void test_read_io_not_absent(void) {
  pay_t p = {9, {0}}, q;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_GATE, 1, &p, sizeof(p)));
  /* both copies unreadable */
  S.hw.read_io[CC_KEY_GATE * 2] = S.hw.read_io[CC_KEY_GATE * 2 + 1] = true;
  TEST_ASSERT_EQUAL(CC_PR_IO, cc_rec_read(&S.hal, CC_KEY_GATE, 1, &q, sizeof(q), NULL));
  /* never-written key with unreadable slots: still I/O, not absent */
  S.hw.read_io[CC_KEY_PROOF_RESV * 2] = S.hw.read_io[CC_KEY_PROOF_RESV * 2 + 1] = true;
  TEST_ASSERT_EQUAL(CC_PR_IO, cc_rec_read(&S.hal, CC_KEY_PROOF_RESV, 1, &q, sizeof(q), NULL));
  /* one copy unreadable (it may hold the newer record): fail closed */
  S.hw.read_io[CC_KEY_GATE * 2] = false;
  TEST_ASSERT_EQUAL(CC_PR_IO, cc_rec_read(&S.hal, CC_KEY_GATE, 1, &q, sizeof(q), NULL));
  /* and no blind write over the readable copy */
  TEST_ASSERT_EQUAL(CC_PR_IO, cc_rec_write(&S.hal, CC_KEY_GATE, 1, &p, sizeof(p)));
}

/* Finding 4: an erase verifies true absence; losing access is not an erase. */
static void test_erase_requires_absence(void) {
  pay_t p = {3, {0}};
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_PROOF_RESV, 1, &p, sizeof(p)));
  S.hw.erase_loses_access = true;
  TEST_ASSERT_EQUAL(CC_PR_IO, cc_rec_erase(&S.hal, CC_KEY_PROOF_RESV));
}

/* Finding 12: sequence order by unsigned modular distance, at the boundary. */
static void put_seq(unsigned copy, uint32_t seq, uint32_t val) {
  uint8_t buf[256];
  memset(buf, 0, sizeof(buf));
  cc_rec_hdr_t *h = (cc_rec_hdr_t *)buf;
  pay_t p = {val, {0}};
  h->magic = CC_REC_MAGIC;
  h->schema = 1;
  h->len = sizeof(p);
  h->seq = seq;
  memcpy(buf + sizeof(*h), &p, sizeof(p));
  h->crc = cc_crc32(buf, sizeof(*h) + sizeof(p));
  memcpy(S.hw.slot[CC_KEY_GATE * 2 + copy], buf, sizeof(buf));
  S.hw.slot_len[CC_KEY_GATE * 2 + copy] = (int)(sizeof(*h) + sizeof(p));
}

static void test_seq_half_range(void) {
  pay_t q;
  put_seq(0, 5, 1);
  put_seq(1, 5u + 0x7FFFFFFFu, 2); /* B ahead by 2^31 - 1: B newer */
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_GATE, 1, &q, sizeof(q), NULL));
  TEST_ASSERT_EQUAL_UINT32(2, q.a);
  put_seq(1, 5u + 0x80000000u, 2); /* exactly half: A - B = 2^31 */
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_GATE, 1, &q, sizeof(q), NULL));
  TEST_ASSERT_EQUAL_UINT32(2, q.a); /* A - B = 2^31 is not "A newer": B chosen, deterministically */
  put_seq(1, 4, 2); /* B behind by one: A newer */
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_GATE, 1, &q, sizeof(q), NULL));
  TEST_ASSERT_EQUAL_UINT32(1, q.a);
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_crc32_vector);
  RUN_TEST(test_roundtrip_and_alternation);
  RUN_TEST(test_torn_write_every_offset);
  RUN_TEST(test_both_corrupt_and_schema);
  RUN_TEST(test_write_failure_and_erase);
  RUN_TEST(test_seq_wrap);
  RUN_TEST(test_read_io_not_absent);
  RUN_TEST(test_erase_requires_absence);
  RUN_TEST(test_seq_half_range);
  return UNITY_END();
}
