/* The phrases of the original. Its texts are in the player's file, with the symbols of a
 * uSpeech, and the framework's speech folder speaks them. */
#include "speech/speech.h"
#include "game.h"
#include "phrase_table.h"

BANK_TABLE(phrase_t, phrase_table);

/* voice_phrase: starts it. The windows stay as they were, because sound_fill can come in the
 * middle of a drawing. */
void *voice_start(void)
{
    const phrase_t *p = phrase_table + voice_phrase;
    uint8_t old = sp_mmu_slot_get(3);

    sp_say_page = PAGE_WAVES;
    tape_take(p->at, voice_text, p->length);
    sp_say_start(voice_text, p->length);
    sp_mmu_slot_map(3, old);
    return 0;
}

/* Makes voice_n samples at voice_to. Returns 0 at the end of the phrase. */
void *voice_make(void)
{
    voice_n = sp_say_make(voice_to, voice_n);
    return (void *)(uintptr_t)(sp_say_segments != 0);
}
