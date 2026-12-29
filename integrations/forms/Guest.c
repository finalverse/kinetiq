#include "Guest.h"
#include "finalverse/civilization_os.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

struct kq_projection {
  fv_civ *cell;
  uint64_t minute;
  uint32_t revision, role;
};
uint32_t kq_role(const char *name) {
  static const char *kinds[] = {"carrier", "echo", "rooted", "porter"};
  for (unsigned i = 0; name && i < 4; i++)
    if (!strcmp(kinds[i], name))
      return (1u << i) | KQ_GREET;
  return 0;
}
int kq_permits(const char *kind, uint32_t action, double metres, double kg,
               int visible) {
  if (!isfinite(metres) || !isfinite(kg) || metres < 0 || kg < 0 ||
      !visible || !(kq_role(kind) & action))
    return 0;
  switch (action) {
  case KQ_CARRY:
    return metres <= 0.44 && kg <= 8;
  case KQ_SURVEY:
    return metres <= 12 && kg == 0;
  case KQ_WITNESS:
    return metres <= 4 && kg == 0;
  case KQ_TOW:
    return metres <= 0.32 && kg <= 15;
  default:
    return 0;
  }
}
void kq_close(kq_projection *host) {
  if (host) {
    fv_civ_destroy(host->cell);
    free(host);
  }
}
kq_projection *kq_open(const char *edition, const char *key) {
  if (!edition || !key || strlen(key) >= 64)
    return NULL;
  kq_projection *host = calloc(1, sizeof(*host));
  if (!host)
    return NULL;
  if (fv_civ_create(FV_CIV_ABI, edition, &host->cell) != FV_OK)
    goto fail;
  const char *keys[] = {key, "river.guide", "river.watch"};
  for (uint32_t i = 0; i < 3; i++) {
    fv_civ_being b = {.struct_size = sizeof(b),
                      .id = i + 1,
                      .kind = i == 0   ? FV_CIV_HUMAN
                              : i == 1 ? FV_CIV_ECHO
                                       : FV_CIV_OTHER,
                      .capabilities = FV_CIV_NOTICE | FV_CIV_BEACON |
                                      (i == 0 ? FV_CIV_HUMAN_INPUT : 0),
                      .species = "original",
                      .form = "binding.v1"};
    strcpy(b.key, keys[i]);
    fv_civ_being found = {.struct_size = sizeof(found)};
    if (fv_civ_register(host->cell, &b) != FV_OK ||
        fv_civ_resolve(host->cell, b.key, &found) != FV_OK || found.id != b.id)
      goto fail;
  }
  return host;
fail:
  kq_close(host);
  return NULL;
}
int kq_observe(kq_projection *h, uint64_t second, uint32_t revision,
               const char *kind) {
  uint32_t role = kq_role(kind);
  if (!h || !role || !revision || second % 60 || second / 60 != h->minute + 1 ||
      second > 86400000)
    return 0;
  if (h->minute &&
      (revision < h->revision || (revision == h->revision && role != h->role)))
    return 0;
  uint64_t tick = second / 60;
  fv_civ_sample samples[] = {{1, FV_CIV_OCCUPIED, 1},
                             {2, FV_CIV_RECEPTIVE, 1},
                             {3, FV_CIV_RECEPTIVE, 1}};
  if (fv_civ_observe(h->cell, tick, (uint32_t)(tick / 1440),
                     (uint32_t)(tick % 1440), samples, 3) != FV_OK)
    return 0;
  h->minute = tick;
  h->revision = revision;
  h->role = role;
  return 1;
}
int kq_round_trip(kq_projection *host, const char *edition, const char *key) {
  if (!host || !host->minute)
    return 0;
  char text[4096];
  uint32_t size = 0;
  fv_civ_time now = {0};
  kq_projection *copy = kq_open(edition, key);
  if (!copy)
    return 0;
  fv_civ_being extra = {.struct_size = sizeof(extra),
                        .id = 4,
                        .kind = FV_CIV_OTHER,
                        .key = "extra",
                        .species = "original",
                        .form = "unbound"};
  int result =
      fv_civ_register(host->cell, &extra) == FV_STOPPED &&
      fv_civ_snapshot(host->cell, text, sizeof(text), &size) == FV_OK &&
      fv_civ_restore(copy->cell, text, size) == FV_OK &&
      fv_civ_clock(copy->cell, &now) == FV_OK && now.tick == host->minute;
  kq_close(copy);
  return result;
}
