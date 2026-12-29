#ifndef KINETIQ_LOCAL_RIVER_H
#define KINETIQ_LOCAL_RIVER_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Pure C17. Host-local projection only. No permission in an appearance. */
enum { KQ_CARRY = 1, KQ_SURVEY = 2, KQ_WITNESS = 4, KQ_TOW = 8, KQ_GREET = 16 };
uint32_t kq_role(const char *kind);
/* KINETIQ form/1 capability filter. Local fixture permission is separate. */
int kq_permits(const char *kind, uint32_t action, double metres, double kg,
               int visible);
typedef struct kq_projection kq_projection;
kq_projection *kq_open(const char *edition, const char *key);
void kq_close(kq_projection *host);
int kq_observe(kq_projection *host, uint64_t second, uint32_t revision,
               const char *kind);
int kq_round_trip(kq_projection *host, const char *edition, const char *key);
#ifdef __cplusplus
}
#endif
#endif
