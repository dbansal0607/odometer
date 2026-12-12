export default function Machine({ running }: { running: boolean }) {
  return (
    <svg
      className={"machine-art " + (running ? "operating" : "")}
      viewBox="0 0 540 300"
      role="img"
      aria-label={running ? "CNC mill operating" : "CNC mill stationary"}
    >
      <defs>
        <pattern
          id="floor"
          width="38"
          height="22"
          patternUnits="userSpaceOnUse"
        >
          <path
            d="M0 0L38 22M38 0L0 22"
            fill="none"
            stroke="#a4c4bd"
            strokeWidth=".6"
          />
        </pattern>
        <linearGradient id="panel" x2=".8" y2="1">
          <stop stopColor="#fafaf1" />
          <stop offset="1" stopColor="#b7ccc3" />
        </linearGradient>
        <linearGradient id="glass" x2="1" y2="1">
          <stop stopColor="#0c3037" />
          <stop offset="1" stopColor="#416361" />
        </linearGradient>
      </defs>
      <rect
        x="0"
        y="158"
        width="540"
        height="142"
        fill="url(#floor)"
        opacity=".55"
      />
      <ellipse
        cx="276"
        cy="253"
        rx="164"
        ry="19"
        fill="#2e5d53"
        opacity=".12"
      />
      <g stroke="#385a54" strokeWidth="1.6" strokeLinejoin="round">
        <path d="M103 181l180 44 116-57v35l-116 61-180-45z" fill="#344c48" />
        <path d="M103 181l180 44v39l-180-45z" fill="#62756c" />
        <path d="M113 64l172 40 100-45-168-33z" fill="#e0e8dc" />
        <path d="M113 64l172 40v134l-172-43z" fill="url(#panel)" />
        <path d="M285 104l100-45v132l-100 47z" fill="#9bb1a5" />
        <path d="M124 78l149 34v99l-149-36z" fill="#657d72" />
        <path
          d="M130 85l68 16v85l-68-17zM205 103l61 15v84l-61-15z"
          fill="url(#glass)"
        />
        <path
          d="M133 92l16 4-15 56zM237 115l16 4-34 68-11-3z"
          fill="#8eada3"
          stroke="none"
          opacity=".24"
        />
        <path d="M141 157l59 14 43-15-58-15z" fill="#81958a" />
        <g className="spindle">
          <path d="M172 101l27 7-1 24-10 7-16-5z" fill="#91a79a" />
          <path d="M181 136l9 2-1 14-5 7-4-9z" fill="#cad6bb" />
        </g>
        <path d="M197 99v89M201 103v85" stroke="#e8ece0" strokeWidth="3" />
        <path d="M128 182l139 34v8l-139-33z" fill="#128076" stroke="none" />
        <path d="M295 112l72-33v100l-72 36z" fill="#c6d3c6" />
        <path d="M303 119l32-15v59l-32 15z" fill="#304d48" />
        <path d="M307 124l23-10v21l-23 10z" fill="#87c5b2" />
        <path d="M310 133l4-2 2-7 3 7 7-6" stroke="#225c51" fill="none" />
        {[0, 1, 2].map((y) =>
          [0, 1, 2].map((x) => (
            <circle
              key={x + "-" + y}
              cx={309 + x * 7}
              cy={151 + y * 5 - x * 3}
              r="1.5"
              fill="#d9e7d4"
              stroke="none"
            />
          )),
        )}
        <path
          d="M345 111l14-7m-14 12 14-7m-14 12 14-7m-14 12 14-7"
          strokeWidth="2"
        />
        <path d="M345 55V34" strokeWidth="4" />
        <path d="M341 34v-9l8-3v10z" fill={running ? "#65d19c" : "#a6b7a9"} />
        <path d="M106 207l173 43m14-5 94-44" stroke="#899c8e" />
      </g>
      <g fill="none" stroke="#71968c" strokeWidth="1">
        <path d="M104 83H65l-16 16H24M385 124h47l15-15h48" />
        <circle cx="104" cy="83" r="3" fill="#699e8f" />
        <circle cx="385" cy="124" r="3" fill="#699e8f" />
      </g>
      <g fill="#52786c" fontFamily="monospace" fontSize="9">
        <text x="24" y="112">
          CNC-001
        </text>
        <text x="447" y="103">
          GW-001
        </text>
      </g>
    </svg>
  );
}
