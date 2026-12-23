// Pure functions shared between the standalone preview and Node tests.
function approvalGate() {
  let approved = null
  return {
    approve(plan) { approved = JSON.stringify(plan) },
    reset() { approved = null },
    matches(plan) { return approved !== null && approved === JSON.stringify(plan) },
    export(plan) {
      if (!this.matches(plan)) throw Error('Review this version before exporting')
      const stamp = new Date().toISOString().replace(/[-:]/g, '').slice(0, 15) + 'Z'
      const lines = ['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Weekproof//Training Week//EN']
      for (const row of plan) {
        const day = row.date.replaceAll('-', '')
        const notes = row.blocks.map(([n,s]) => n+' min '+s).join('\\n')
        lines.push('BEGIN:VEVENT','UID:'+day+'@weekproof.example','DTSTAMP:'+stamp,
          'DTSTART;VALUE=DATE:'+day, 'SUMMARY:'+row.kind+' - '+row.minutes+' min',
          'DESCRIPTION:'+notes,'END:VEVENT')
      }
      lines.push('END:VCALENDAR')
      // All calendar strings are ASCII from the fixed catalog.
      return lines.map(line => line.replace(/(.{73})(?=.)/g,'$1\r\n ')).join('\r\n')+'\r\n'
    }
  }
}
if (typeof module !== 'undefined') module.exports = approvalGate
